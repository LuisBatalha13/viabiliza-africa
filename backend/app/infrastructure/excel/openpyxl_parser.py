import csv
from decimal import Decimal, InvalidOperation
from io import BytesIO, StringIO
import re

from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

from app.application.interfaces.excel_parser import ExcelCostItemRow, IExcelParser
from app.domain.exceptions.domain_exceptions import ValidationError


def build_cost_items_template_xlsx() -> bytes:
    """Gera ficheiro Excel modelo (.xlsx) pronto a preencher para ingestão de custos."""
    wb = Workbook()
    ws = wb.active
    ws.title = "Itens de Custo"
    headers = [
        "tipo",
        "categoria",
        "descricao",
        "quantidade",
        "unidade",
        "preco_unitario",
        "moeda",
        "fornecedor",
        "nif_fornecedor",
        "centro_custo",
        "classe_activo",
        "grupo_custo",
    ]
    ws.append(headers)
    header_fill = PatternFill(start_color="0F2B46", end_color="0F2B46", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    for idx, cell in enumerate(ws[1], start=1):
        cell.fill = header_fill
        cell.font = header_font
        ws.column_dimensions[get_column_letter(idx)].width = 18

    ws.append([
        "capex",
        "Equipamento",
        "Tractor Agrícola 75CV",
        2,
        "Unidade",
        18500000,
        "AOA",
        "Fornecedor Exemplo Lda",
        "5417001234",
        "producao",
        "equipment",
        "infraestrutura",
    ])
    ws.append([
        "opex",
        "Energia",
        "Combustível Diesel Mensal",
        1200,
        "Litro",
        300,
        "AOA",
        "Sonangol Distribuidora",
        "5410000001",
        "producao",
        "",
        "operacional",
    ])
    out = BytesIO()
    wb.save(out)
    return out.getvalue()


class OpenpyxlExcelParser(IExcelParser):
    """
    Parser Excel/CSV para importação OPEX/CAPEX (UC13).
    Colunas esperadas: tipo, categoria, descricao, quantidade, unidade, preco_unitario, fornecedor, ...
    """

    HEADERS = {
        "tipo": "item_type",
        "type": "item_type",
        "item_type": "item_type",
        "categoria": "category",
        "category": "category",
        "descricao": "description",
        "descrição": "description",
        "description": "description",
        "quantidade": "quantity",
        "qtd": "quantity",
        "qty": "quantity",
        "quantity": "quantity",
        "unidade": "unit",
        "unit": "unit",
        "preco_unitario": "unit_price",
        "preço_unitário": "unit_price",
        "preco unitario": "unit_price",
        "preço unitário": "unit_price",
        "unit_price": "unit_price",
        "fornecedor": "supplier_name",
        "supplier": "supplier_name",
        "supplier_name": "supplier_name",
        "nif": "supplier_nif",
        "nif_fornecedor": "supplier_nif",
        "supplier_nif": "supplier_nif",
        "centro_custo": "cost_center",
        "centro de custo": "cost_center",
        "cost_center": "cost_center",
        "classe_activo": "asset_class",
        "classe ativo": "asset_class",
        "asset_class": "asset_class",
        "grupo_custo": "cost_group",
        "grupo de custo": "cost_group",
        "cost_group": "cost_group",
        "moeda": "currency",
        "currency": "currency",
    }

    def parse_cost_items(self, file_bytes: bytes) -> list[ExcelCostItemRow]:
        if len(file_bytes) > self.MAX_FILE_BYTES:
            raise ValidationError(
                f"Ficheiro excede o limite de {self.MAX_FILE_BYTES // (1024 * 1024)} MB por upload"
            )

        rows = self._extract_rows(file_bytes)
        if len(rows) < 2:
            raise ValidationError("Ficheiro deve ter cabeçalho e pelo menos uma linha de dados")

        header_map = self._map_headers(rows[0])
        non_empty_rows = [
            (index, row)
            for index, row in enumerate(rows[1:], start=2)
            if not self._is_empty_row(row)
        ]
        if len(non_empty_rows) > self.MAX_ROWS:
            raise ValidationError(
                f"Importação limitada a {self.MAX_ROWS} linhas por upload"
            )

        items: list[ExcelCostItemRow] = []
        for index, row in non_empty_rows:
            try:
                items.append(self._parse_row(row, header_map, index))
            except ValidationError:
                raise
            except Exception as exc:
                raise ValidationError(f"Erro na linha {index}: {exc}") from exc

        if not items:
            raise ValidationError("Nenhum item válido encontrado no ficheiro")
        return items

    @staticmethod
    def _extract_rows(file_bytes: bytes) -> list[tuple]:
        if file_bytes[:4] == b"PK\x03\x04":
            try:
                workbook = load_workbook(BytesIO(file_bytes), read_only=True, data_only=True)
                sheet = workbook.active
                return list(sheet.iter_rows(values_only=True))
            except Exception as exc:
                raise ValidationError(f"Ficheiro Excel inválido: {exc}") from exc

        if file_bytes[:4] == b"\xd0\xcf\x11\xe0":
            raise ValidationError(
                "Formato .xls antigo não suportado. Guarde o ficheiro como .xlsx ou .csv."
            )

        try:
            text = file_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            try:
                text = file_bytes.decode("latin-1")
            except UnicodeDecodeError as exc:
                raise ValidationError("Ficheiro inválido. Utilize .xlsx ou .csv.") from exc

        sample = text[:2048]
        delimiter = ";" if sample.count(";") >= sample.count(",") else ","
        return [tuple(row) for row in csv.reader(StringIO(text), delimiter=delimiter)]

    def _map_headers(self, header_row: tuple) -> dict[int, str]:
        mapping: dict[int, str] = {}
        for col_index, cell in enumerate(header_row):
            if cell is None:
                continue
            key = str(cell).strip().lower()
            if key in self.HEADERS:
                mapping[col_index] = self.HEADERS[key]
        required = {"item_type", "category", "description", "quantity", "unit_price"}
        found = set(mapping.values())
        if not required.issubset(found):
            missing = required - found
            raise ValidationError(
                f"Colunas obrigatórias em falta no ficheiro: {', '.join(sorted(missing))}"
            )
        return mapping

    def _parse_row(
        self, row: tuple, header_map: dict[int, str], line_number: int
    ) -> ExcelCostItemRow:
        data: dict = {}
        for col_index, field_name in header_map.items():
            value = row[col_index] if col_index < len(row) else None
            data[field_name] = value

        item_type = str(data.get("item_type", "")).strip().lower()
        if item_type not in ("opex", "capex"):
            raise ValidationError(f"Linha {line_number}: tipo deve ser 'opex' ou 'capex'")

        quantity = self._to_decimal(data.get("quantity"), line_number, "quantidade")
        unit_price = self._to_decimal(data.get("unit_price"), line_number, "preço unitário")
        if quantity <= 0:
            raise ValidationError(f"Linha {line_number}: quantidade deve ser > 0")
        if unit_price < 0:
            raise ValidationError(f"Linha {line_number}: preço unitário inválido")

        return ExcelCostItemRow(
            item_type=item_type,
            category=str(data.get("category", "")).strip(),
            description=str(data.get("description", "")).strip(),
            quantity=quantity,
            unit=str(data.get("unit") or "un").strip(),
            unit_price=unit_price,
            supplier_name=(
                str(data["supplier_name"]).strip() if data.get("supplier_name") else None
            ),
            supplier_nif=(
                str(data["supplier_nif"]).strip().upper().replace(" ", "")
                if data.get("supplier_nif")
                else None
            ),
            cost_center=(
                str(data["cost_center"]).strip() if data.get("cost_center") else None
            ),
            asset_class=(
                str(data["asset_class"]).strip() if data.get("asset_class") else None
            ),
            cost_group=(
                str(data["cost_group"]).strip() if data.get("cost_group") else None
            ),
            currency=(
                str(data["currency"]).strip().upper() if data.get("currency") else None
            ),
        )

    @staticmethod
    def _to_decimal(value, line_number: int, field: str) -> Decimal:
        if value is None or str(value).strip() == "":
            raise ValidationError(f"Linha {line_number}: {field} é obrigatório")
        if isinstance(value, (int, float, Decimal)):
            try:
                return Decimal(str(value))
            except (InvalidOperation, ValueError) as exc:
                raise ValidationError(f"Linha {line_number}: {field} inválido") from exc

        raw = str(value).strip()
        cleaned = re.sub(r"[^\d,.\-]", "", raw)
        if not cleaned:
            raise ValidationError(f"Linha {line_number}: {field} inválido")
        # Suporta formatação PT/AO (ex: 250.000,00) e US (ex: 250,000.00)
        if "," in cleaned and "." in cleaned:
            if cleaned.rfind(",") > cleaned.rfind("."):
                cleaned = cleaned.replace(".", "").replace(",", ".")
            else:
                cleaned = cleaned.replace(",", "")
        elif "," in cleaned:
            parts = cleaned.split(",")
            cleaned = cleaned.replace(",", ".") if len(parts[-1]) <= 2 else cleaned.replace(",", "")
        elif "." in cleaned:
            parts = cleaned.split(".")
            if len(parts) > 2 or (len(parts) == 2 and len(parts[-1]) == 3 and len(parts[0].lstrip("-")) >= 1):
                cleaned = cleaned.replace(".", "")

        try:
            return Decimal(cleaned)
        except (InvalidOperation, ValueError) as exc:
            raise ValidationError(f"Linha {line_number}: {field} inválido") from exc

    @staticmethod
    def _is_empty_row(row: tuple) -> bool:
        return all(cell is None or str(cell).strip() == "" for cell in row)
