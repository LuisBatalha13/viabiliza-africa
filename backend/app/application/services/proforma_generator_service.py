"""Serviço de geração automática de Facturas Pró-Forma bancárias (Aviso 10 BNA / BDA / BFA)."""

from __future__ import annotations

import datetime
from decimal import Decimal
import html as html_lib
from typing import Any


class ProformaGeneratorService:
    """Gera Facturas Pró-Forma oficiais com especificações técnicas e orçamentos calibrados para Angola."""

    SECTOR_CATALOGS: dict[str, list[dict[str, Any]]] = {
        "agricultura": [
            {
                "ref": "AGR-TRAC-90",
                "description": "Tractor Agrícola 4x4 90HP com Cabine Climatizada e Tomada de Força Dupla",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("32000000"),
            },
            {
                "ref": "AGR-GRAD-24",
                "description": "Grade de Discos Hidráulica 24 Discos com Chassis Reforçado",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("6500000"),
            },
            {
                "ref": "AGR-REGA-SOL",
                "description": "Sistema de Rega Gota-a-Gota e Aspersão com Bomba Solar para 5 Hectares",
                "quantity": 1,
                "unit": "conjunto",
                "unit_price": Decimal("7500000"),
            },
            {
                "ref": "AGR-REB-5T",
                "description": "Reboque Agrícola Monobloco Basculante Hidráulico 5 Toneladas",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("4000000"),
            },
        ],
        "industria": [
            {
                "ref": "IND-LINHA-MOAG",
                "description": "Linha Semi-Automatizada de Moagem e Ensaque de Farinha 2 Toneladas/Hora",
                "quantity": 1,
                "unit": "linha",
                "unit_price": Decimal("35000000"),
            },
            {
                "ref": "IND-GER-150KVA",
                "description": "Gerador Industrial Silenciado 150 kVA Motor Perkins / Stamford c/ QTA",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("12000000"),
            },
            {
                "ref": "IND-EMP-25T",
                "description": "Empilhador Eléctrico de Armazém 2.5T com Torre Triplex 4.5m e Carregador",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("6500000"),
            },
        ],
        "lavandaria": [
            {
                "ref": "LAV-BAR-50KG",
                "description": "Lavadora Industrial com Barreira Sanitária 50kg Alta Velocidade Inox",
                "quantity": 2,
                "unit": "unidade",
                "unit_price": Decimal("15000000"),
            },
            {
                "ref": "LAV-SEC-40KG",
                "description": "Secador Rotativo Industrial a Gás 40kg com Controlo Térmico Inteligente",
                "quantity": 2,
                "unit": "unidade",
                "unit_price": Decimal("6500000"),
            },
            {
                "ref": "LAV-CAL-25M",
                "description": "Calandra de Passar a Ferro Industrial de Alta Produção 2.5m a Vapor",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("7000000"),
            },
        ],
        "comercio": [
            {
                "ref": "COM-CAM-FRIO",
                "description": "Câmara Frigorífica Modular Bitemperatura 60m³ com Compressor Silenciado",
                "quantity": 1,
                "unit": "conjunto",
                "unit_price": Decimal("14000000"),
            },
            {
                "ref": "COM-VIAT-DIST",
                "description": "Viatura Comercial Caixa Isotérmica de Distribuição 3.5T com Grupo de Frio",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("22000000"),
            },
            {
                "ref": "COM-MUR-ILHAS",
                "description": "Murais e Ilhas Frigoríficas de Conservação e Expositoras de Produtos",
                "quantity": 2,
                "unit": "unidade",
                "unit_price": Decimal("3500000"),
            },
            {
                "ref": "COM-POS-SIST",
                "description": "Sistema Integrado de Facturação POS, Leitores Barcode e Servidor Local AGT",
                "quantity": 1,
                "unit": "conjunto",
                "unit_price": Decimal("3000000"),
            },
        ],
        "restauracao": [
            {
                "ref": "RES-FORN-ROT",
                "description": "Forno Rotativo a Gás para Panificação e Confeitaria 120 Tabuleiros",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("16000000"),
            },
            {
                "ref": "RES-AMASS-80",
                "description": "Amassadeira Espiral Industrial com Cuba Inox 80kg Dupla Velocidade",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("5000000"),
            },
            {
                "ref": "RES-BANC-FRIO",
                "description": "Bancadas Inox de Preparação, Fogão Industrial 6 Bocas e Abatedor de Frio",
                "quantity": 1,
                "unit": "conjunto",
                "unit_price": Decimal("6500000"),
            },
        ],
        "logistica": [
            {
                "ref": "LOG-CAM-8T",
                "description": "Camião de Carga Geral com Taipal Elevatório Hidráulico 8 Toneladas",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("38000000"),
            },
            {
                "ref": "LOG-EMP-35T",
                "description": "Empilhador Todo-o-Terreno a Diesel 3.5 Toneladas Cabine Fechada",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("12500000"),
            },
            {
                "ref": "LOG-PORT-ELEC",
                "description": "Porta-Paletes Eléctricos e Balança Industrial de Pesagem de Plataforma",
                "quantity": 2,
                "unit": "unidade",
                "unit_price": Decimal("2500000"),
            },
        ],
        "servicos": [
            {
                "ref": "SRV-RACK-TI",
                "description": "Servidor Local Blindado em Rack com UPS Online 10kVA e Firewall Integrada",
                "quantity": 1,
                "unit": "conjunto",
                "unit_price": Decimal("7500000"),
            },
            {
                "ref": "SRV-WORK-STAT",
                "description": "Estações de Trabalho Profissionais (Workstations) com Monitores Duplos",
                "quantity": 6,
                "unit": "unidade",
                "unit_price": Decimal("1200000"),
            },
            {
                "ref": "SRV-VRF-CLIM",
                "description": "Sistema Central de Climatização VRF Inverter com Filtros de Alta Eficiência",
                "quantity": 1,
                "unit": "conjunto",
                "unit_price": Decimal("7500000"),
            },
        ],
        "default": [
            {
                "ref": "EQP-MAQ-IND",
                "description": "Equipamento Industrial de Processamento e Linha de Operação Primária",
                "quantity": 1,
                "unit": "conjunto",
                "unit_price": Decimal("30000000"),
            },
            {
                "ref": "EQP-GER-SUP",
                "description": "Gerador de Emergência Silenciado 100 kVA com Estabilizador Trifásico",
                "quantity": 1,
                "unit": "unidade",
                "unit_price": Decimal("10000000"),
            },
            {
                "ref": "EQP-LOG-APOIO",
                "description": "Equipamentos Auxiliares de Movimentação, Informática e Apoio Operacional",
                "quantity": 1,
                "unit": "conjunto",
                "unit_price": Decimal("5000000"),
            },
        ],
    }

    DEFAULT_SUPPLIER = {
        "name": "AngoEquip Máquinas & Equipamentos Industriais, Lda",
        "nif": "5418002931",
        "address": "Pólo Industrial de Viana, Km 25, Estrada de Catete, Luanda - Angola",
        "phone": "+244 923 884 102 / +244 931 550 200",
        "email": "comercial@angoequip.co.ao",
        "website": "www.angoequip.co.ao",
        "bank_name": "Banco Angolano de Investimentos (BAI)",
        "iban": "AO06 0040 0000 9821 7364 1029 3",
        "swift": "BAINAA",
    }

    def generate(
        self,
        *,
        sector: str = "agricultura",
        target_budget: Decimal | float | None = None,
        client_name: str | None = None,
        client_tax_id: str | None = None,
        client_address: str | None = None,
        supplier_name: str | None = None,
        supplier_nif: str | None = None,
        custom_items: list[dict[str, Any]] | None = None,
        tax_exempt: bool = True,
    ) -> dict[str, Any]:
        """Gera Factura Pró-Forma com itens realistas ajustados ao montante pretendido."""
        now = datetime.datetime.now()
        year = now.year
        seq = int(now.strftime("%m%d%H%M")) % 10000
        invoice_number = f"FP-{year}/{seq:04d}"
        issue_date = now.strftime("%d/%m/%Y")
        validity_days = 90
        due_date = (now + datetime.timedelta(days=validity_days)).strftime("%d/%m/%Y")

        # 1. Obter itens base
        sector_key = sector.lower().strip()
        matched_catalog = self.SECTOR_CATALOGS.get(sector_key)
        if not matched_catalog:
            for k in self.SECTOR_CATALOGS:
                if k in sector_key:
                    matched_catalog = self.SECTOR_CATALOGS[k]
                    break
        if not matched_catalog:
            matched_catalog = self.SECTOR_CATALOGS["default"]

        items: list[dict[str, Any]] = []
        if custom_items and len(custom_items) > 0:
            for idx, c_item in enumerate(custom_items, 1):
                desc = str(c_item.get("description") or f"Equipamento {idx}")
                qty = Decimal(str(c_item.get("quantity") or 1))
                price = Decimal(str(c_item.get("unit_price") or 0))
                total = qty * price
                items.append({
                    "ref": f"EQP-{idx:02d}",
                    "description": desc,
                    "quantity": int(qty) if qty % 1 == 0 else float(qty),
                    "unit": str(c_item.get("unit") or "unidade"),
                    "unit_price": float(price),
                    "total_price": float(total),
                })
        else:
            base_items = [dict(x) for x in matched_catalog]
            catalog_sum = sum(Decimal(str(it["quantity"])) * Decimal(str(it["unit_price"])) for it in base_items)

            if target_budget and Decimal(str(target_budget)) > 0:
                target = Decimal(str(target_budget))
                ratio = target / catalog_sum
                scaled_items: list[dict[str, Any]] = []
                running_total = Decimal("0")
                for i, it in enumerate(base_items):
                    qty = it["quantity"]
                    raw_price = Decimal(str(it["unit_price"])) * ratio
                    # Arredondar para múltiplos de 50.000 Kwanzas para parecer profissional
                    rounded_price = (raw_price / Decimal("50000")).quantize(Decimal("1")) * Decimal("50000")
                    if rounded_price <= Decimal("0"):
                        rounded_price = Decimal("100000")
                    item_total = Decimal(str(qty)) * rounded_price
                    running_total += item_total
                    scaled_items.append({
                        "ref": it["ref"],
                        "description": it["description"],
                        "quantity": qty,
                        "unit": it["unit"],
                        "unit_price": float(rounded_price),
                        "total_price": float(item_total),
                    })
                # Ajustar diferença no primeiro item para bater o total exato
                diff = target - running_total
                if scaled_items and abs(diff) > Decimal("0"):
                    q0 = Decimal(str(scaled_items[0]["quantity"]))
                    adjusted_p = Decimal(str(scaled_items[0]["unit_price"])) + (diff / q0)
                    scaled_items[0]["unit_price"] = float(adjusted_p)
                    scaled_items[0]["total_price"] = float(q0 * adjusted_p)
                items = scaled_items
            else:
                for it in base_items:
                    q = it["quantity"]
                    p = it["unit_price"]
                    tot = Decimal(str(q)) * Decimal(str(p))
                    items.append({
                        "ref": it["ref"],
                        "description": it["description"],
                        "quantity": q,
                        "unit": it["unit"],
                        "unit_price": float(p),
                        "total_price": float(tot),
                    })

        subtotal = sum(Decimal(str(it["total_price"])) for it in items)
        tax_rate = Decimal("0.00") if tax_exempt else Decimal("0.14")
        tax_amount = subtotal * tax_rate
        total_amount = subtotal + tax_amount

        # 2. Fornecedor e Cliente
        supplier = dict(self.DEFAULT_SUPPLIER)
        if supplier_name:
            supplier["name"] = supplier_name
        if supplier_nif:
            supplier["nif"] = supplier_nif

        client = {
            "name": client_name or "EMPRESA PROMOTORA DO PROJECTO",
            "tax_id": client_tax_id or "5000000000",
            "address": client_address or "Angola",
        }

        # 3. Termos Comerciais e Bancários
        tax_note = (
            "Isenção de IVA nos termos do Regime de Incentivos ao Investimento Privado / Código do IVA "
            "(Aquisição de Bens de Capital e Equipamento Industrial de Produção Nacional)."
            if tax_exempt
            else "IVA à taxa geral de 14% incluído."
        )

        commercial_terms = [
            "Condições de Pagamento: Financiamento Bancário / Crédito de Investimento a Médio/Longo Prazo "
            "(Linha de Crédito BNA Aviso 10/2022, BDA, BFA ou BAI).",
            f"Prazo de Entrega: 30 a 60 dias após emissão da garantia bancária ou desembolso de crédito.",
            "Garantia Técnica: 24 meses contra defeitos de fabrico, com assistência técnica local e sobressalentes.",
            "Instalação e Arranque: Inclui transporte CIF, montagem, comissionamento e formação operacional dos técnicos.",
            f"Validade da Proposta: {validity_days} dias a contar da data de emissão.",
        ]

        # 4. Texto em formato bruto compatível com o extractor
        raw_text_lines = [
            f"{supplier['name'].upper()}",
            f"NIF: {supplier['nif']}",
            f"Endereço: {supplier['address']}",
            f"FACTURA PRÓ-FORMA Nº {invoice_number}",
            f"Data: {issue_date}",
            f"Validade: {due_date}",
            f"Cliente: {client['name']}",
            f"NIF Cliente: {client['tax_id']}",
            f"Morada Cliente: {client['address']}",
            "",
            "Ref | Descrição | Qtd | Preço Unitário (Kz) | Total (Kz)",
        ]
        for it in items:
            raw_text_lines.append(
                f"{it['ref']} | {it['description']} | {it['quantity']} {it['unit']} | {it['unit_price']:,.2f} | {it['total_price']:,.2f}"
            )
        raw_text_lines.extend([
            f"Subtotal: {subtotal:,.2f} Kz",
            f"IVA (14%): {tax_amount:,.2f} Kz",
            f"Total da Proposta: {total_amount:,.2f} Kz",
            "",
            tax_note,
            "Condições de Pagamento: Crédito Bancário BNA Aviso 10 / BDA / BFA / BAI",
            f"Coordenadas Bancárias: {supplier['bank_name']} | IBAN: {supplier['iban']}",
        ])
        raw_text = "\n".join(raw_text_lines)

        # 5. HTML elegante pronto para PDF / visualização
        html = self._render_proforma_html(
            supplier=supplier,
            client=client,
            invoice_number=invoice_number,
            issue_date=issue_date,
            due_date=due_date,
            items=items,
            subtotal=subtotal,
            tax_rate=tax_rate,
            tax_amount=tax_amount,
            total_amount=total_amount,
            tax_note=tax_note,
            commercial_terms=commercial_terms,
            validity_days=validity_days,
        )

        capex_items = [
            {
                "description": it["description"],
                "quantity": it["quantity"],
                "unit_price": it["unit_price"],
                "total": it["total_price"],
                "category": "Equipamentos e Máquinas",
            }
            for it in items
        ]

        return {
            "invoice_number": invoice_number,
            "issue_date": issue_date,
            "due_date": due_date,
            "validity_days": validity_days,
            "supplier": supplier,
            "client": client,
            "items": items,
            "subtotal": float(subtotal),
            "tax_rate": float(tax_rate),
            "tax_amount": float(tax_amount),
            "total_amount": float(total_amount),
            "tax_note": tax_note,
            "commercial_terms": commercial_terms,
            "raw_text": raw_text,
            "html": html,
            # Estrutura directa para alimentar o extractor e o form do Wizard
            "extracted": {
                "document_type": "factura_proforma",
                "total_budget": float(total_amount),
                "capex_items": capex_items,
                "supplier_name": supplier["name"],
                "supplier_nif": supplier["nif"],
                "currency": "AOA",
                "fields_found": len(capex_items) + 4,
            },
        }

    @staticmethod
    def _esc(val: Any) -> str:
        return html_lib.escape(str(val or ""), quote=True)

    def render_html_from_data(self, proforma_data: dict[str, Any]) -> tuple[str, dict[str, Any]]:
        """Reconstrói HTML escapado e validado exclusivamente a partir de proforma_data estruturado."""
        raw_supplier = proforma_data.get("supplier") if isinstance(proforma_data.get("supplier"), dict) else {}
        supplier = {
            "name": str(raw_supplier.get("name") or "Fornecedor Credenciado Angola, Lda."),
            "nif": str(raw_supplier.get("nif") or "5417208914"),
            "address": str(raw_supplier.get("address") or "Luanda, Angola"),
            "phone": str(raw_supplier.get("phone") or "+244 923 000 000"),
            "email": str(raw_supplier.get("email") or "comercial@fornecedor.co.ao"),
            "bank_name": str(raw_supplier.get("bank_name") or "Banco Angolano de Investimentos (BAI)"),
            "iban": str(raw_supplier.get("iban") or "AO06.0040.0000.0000.0000.0000.0"),
            "swift": str(raw_supplier.get("swift") or "BAIPAOLU"),
        }
        raw_client = proforma_data.get("client") if isinstance(proforma_data.get("client"), dict) else {}
        client = {
            "name": str(raw_client.get("name") or "Empresa Promotora do Projecto, Lda."),
            "tax_id": str(raw_client.get("tax_id") or "N/D"),
            "address": str(raw_client.get("address") or "Luanda, República de Angola"),
        }
        items: list[dict[str, Any]] = []
        raw_items = proforma_data.get("items") if isinstance(proforma_data.get("items"), list) else []
        for idx, it in enumerate(raw_items[:200], start=1):
            if not isinstance(it, dict):
                continue
            qty = max(Decimal("0"), Decimal(str(it.get("quantity") or 1)))
            unit_px = max(Decimal("0"), Decimal(str(it.get("unit_price") or 0)))
            tot_px = qty * unit_px
            items.append(
                {
                    "ref": str(it.get("ref") or f"ITEM-{idx:02d}"),
                    "description": str(it.get("description") or "Equipamento / Fornecimento"),
                    "quantity": float(qty) if qty % 1 else int(qty),
                    "unit": str(it.get("unit") or "un"),
                    "unit_price": float(unit_px),
                    "total_price": float(tot_px),
                }
            )
        subtotal = sum((Decimal(str(it["total_price"])) for it in items), Decimal("0"))
        try:
            tax_rate = max(Decimal("0"), min(Decimal("1"), Decimal(str(proforma_data.get("tax_rate", 0)))))
        except Exception:
            tax_rate = Decimal("0")
        tax_amount = subtotal * tax_rate
        total_amount = subtotal + tax_amount
        invoice_number = str(proforma_data.get("invoice_number") or f"FP-{datetime.datetime.now().strftime('%Y%m%d')}-01")
        issue_date = str(proforma_data.get("issue_date") or datetime.datetime.now().strftime("%d/%m/%Y"))
        validity_days = max(1, min(365, int(proforma_data.get("validity_days") or 90)))
        due_date = str(proforma_data.get("due_date") or (datetime.datetime.now() + datetime.timedelta(days=validity_days)).strftime("%d/%m/%Y"))
        tax_note = str(proforma_data.get("tax_note") or "Enquadramento fiscal conforme Código do IVA de Angola.")
        raw_terms = proforma_data.get("commercial_terms") if isinstance(proforma_data.get("commercial_terms"), list) else []
        commercial_terms = [str(t) for t in raw_terms[:12]]
        html = self._render_proforma_html(
            supplier=supplier,
            client=client,
            invoice_number=invoice_number,
            issue_date=issue_date,
            due_date=due_date,
            items=items,
            subtotal=subtotal,
            tax_rate=tax_rate,
            tax_amount=tax_amount,
            total_amount=total_amount,
            tax_note=tax_note,
            commercial_terms=commercial_terms,
            validity_days=validity_days,
        )
        normalized = {
            **proforma_data,
            "invoice_number": invoice_number,
            "issue_date": issue_date,
            "due_date": due_date,
            "validity_days": validity_days,
            "supplier": supplier,
            "client": client,
            "items": items,
            "subtotal": float(subtotal),
            "tax_rate": float(tax_rate),
            "tax_amount": float(tax_amount),
            "total_amount": float(total_amount),
            "tax_note": tax_note,
            "commercial_terms": commercial_terms,
            "html": html,
        }
        return html, normalized

    def _render_proforma_html(
        self,
        *,
        supplier: dict[str, str],
        client: dict[str, str],
        invoice_number: str,
        issue_date: str,
        due_date: str,
        items: list[dict[str, Any]],
        subtotal: Decimal,
        tax_rate: Decimal,
        tax_amount: Decimal,
        total_amount: Decimal,
        tax_note: str,
        commercial_terms: list[str],
        validity_days: int = 90,
    ) -> str:
        e = self._esc
        items_rows = ""
        for it in items:
            items_rows += f"""
            <tr>
                <td style="padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-family: monospace; font-size: 11px; color: #475569;">{e(it['ref'])}</td>
                <td style="padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 12px; color: #1e293b; font-weight: 500;">
                    {e(it['description'])}
                </td>
                <td style="padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 12px; text-align: center; color: #334155;">{e(it['quantity'])} {e(it['unit'])}</td>
                <td style="padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 12px; text-align: right; font-family: monospace; color: #334155;">{float(it['unit_price']):,.2f} Kz</td>
                <td style="padding: 10px 12px; border-bottom: 1px solid #e2e8f0; font-size: 12px; text-align: right; font-family: monospace; font-weight: 600; color: #0f172a;">{float(it['total_price']):,.2f} Kz</td>
            </tr>
            """

        terms_li = "".join(f"<li style='margin-bottom: 4px;'>{e(t)}</li>" for t in commercial_terms)

        return f"""<!DOCTYPE html>
<html lang="pt">
<head>
    <meta charset="UTF-8">
    <title>Factura Pró-Forma {e(invoice_number)}</title>
    <style>
        @page {{ size: A4; margin: 15mm; }}
        body {{ font-family: 'Segoe UI', -apple-system, BlinkMacSystemFont, Roboto, Helvetica, Arial, sans-serif; color: #0f172a; margin: 0; padding: 20px; line-height: 1.5; font-size: 13px; background: #fff; }}
        .header {{ display: flex; justify-content: space-between; border-bottom: 2px solid #0d9488; padding-bottom: 16px; margin-bottom: 20px; }}
        .brand {{ max-width: 60%; }}
        .brand h1 {{ font-size: 18px; margin: 0 0 4px 0; color: #0f172a; text-transform: uppercase; font-weight: 800; letter-spacing: -0.5px; }}
        .brand p {{ font-size: 11px; color: #475569; margin: 2px 0; }}
        .invoice-box {{ text-align: right; }}
        .invoice-box h2 {{ margin: 0; font-size: 20px; color: #0d9488; font-weight: 800; letter-spacing: 0.5px; }}
        .invoice-box .meta {{ font-size: 11px; color: #475569; margin-top: 4px; }}
        .parties {{ display: flex; justify-content: space-between; margin-bottom: 24px; background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 14px 18px; }}
        .party-col {{ width: 48%; }}
        .party-title {{ font-size: 10px; font-weight: 700; text-transform: uppercase; color: #64748b; letter-spacing: 0.5px; margin-bottom: 4px; }}
        .party-name {{ font-size: 14px; font-weight: 700; color: #0f172a; margin-bottom: 2px; }}
        .party-desc {{ font-size: 11px; color: #475569; margin: 2px 0; }}
        table.items-table {{ width: 100%; border-collapse: collapse; margin-bottom: 20px; }}
        table.items-table th {{ background: #0f172a; color: #fff; padding: 10px 12px; font-size: 11px; text-transform: uppercase; letter-spacing: 0.5px; text-align: left; }}
        .totals-container {{ display: flex; justify-content: flex-end; margin-bottom: 24px; }}
        .totals-table {{ width: 340px; border-collapse: collapse; }}
        .totals-table td {{ padding: 6px 12px; font-size: 12px; }}
        .totals-table tr.grand-total {{ background: #0d9488; color: #ffffff; font-weight: 800; font-size: 14px; }}
        .totals-table tr.grand-total td {{ color: #ffffff; padding: 10px 12px; }}
        .section-box {{ background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 12px 16px; margin-bottom: 16px; }}
        .section-box h4 {{ margin: 0 0 6px 0; font-size: 11px; font-weight: 700; text-transform: uppercase; color: #0d9488; }}
        .bank-details {{ display: flex; gap: 20px; font-size: 11px; color: #334155; }}
        .signatures {{ margin-top: 40px; display: flex; justify-content: space-between; page-break-inside: avoid; }}
        .sig-block {{ width: 42%; text-align: center; border-top: 1px solid #94a3b8; padding-top: 8px; font-size: 11px; color: #475569; }}
        .badge-stamp {{ display: inline-block; padding: 4px 10px; border-radius: 6px; background: #ccfbf1; color: #0f766e; font-size: 11px; font-weight: 700; text-transform: uppercase; }}
    </style>
</head>
<body>
    <div class="header">
        <div class="brand">
            <h1>{e(supplier['name'])}</h1>
            <p><strong>NIF:</strong> {e(supplier['nif'])} &bull; <strong>Registo Comercial:</strong> Conservatória de Luanda</p>
            <p>{e(supplier['address'])}</p>
            <p><strong>Tel:</strong> {e(supplier['phone'])} &bull; <strong>Email:</strong> {e(supplier['email'])}</p>
        </div>
        <div class="invoice-box">
            <h2>FACTURA PRÓ-FORMA</h2>
            <div class="meta">
                <div><strong>Nº:</strong> {e(invoice_number)}</div>
                <div><strong>Data:</strong> {e(issue_date)}</div>
                <div><strong>Validade:</strong> {e(due_date)} ({int(validity_days)} dias)</div>
                <div style="margin-top: 6px;"><span class="badge-stamp">Candidatura Bancária</span></div>
            </div>
        </div>
    </div>

    <div class="parties">
        <div class="party-col">
            <div class="party-title">Emitente / Fornecedor Credenciado</div>
            <div class="party-name">{e(supplier['name'])}</div>
            <div class="party-desc">NIF: {e(supplier['nif'])}</div>
            <div class="party-desc">{e(supplier['address'])}</div>
        </div>
        <div class="party-col">
            <div class="party-title">Cliente / Promotor do Projecto</div>
            <div class="party-name">{e(client['name'])}</div>
            <div class="party-desc">NIF / BI: {e(client['tax_id'])}</div>
            <div class="party-desc">{e(client['address'])}</div>
        </div>
    </div>

    <table class="items-table">
        <thead>
            <tr>
                <th style="width: 12%;">Ref</th>
                <th style="width: 48%;">Descrição do Equipamento / Especificação Técnica</th>
                <th style="width: 12%; text-align: center;">Qtd</th>
                <th style="width: 14%; text-align: right;">Preço Unit.</th>
                <th style="width: 14%; text-align: right;">Total Líquido</th>
            </tr>
        </thead>
        <tbody>
            {items_rows}
        </tbody>
    </table>

    <div class="totals-container">
        <table class="totals-table">
            <tr>
                <td style="color: #64748b;">Subtotal Ilíquido:</td>
                <td style="text-align: right; font-family: monospace; font-weight: 600;">{subtotal:,.2f} Kz</td>
            </tr>
            <tr>
                <td style="color: #64748b;">IVA ({float(tax_rate)*100:.0f}%):</td>
                <td style="text-align: right; font-family: monospace; font-weight: 600;">{tax_amount:,.2f} Kz</td>
            </tr>
            <tr class="grand-total">
                <td>TOTAL GERAL (AOA):</td>
                <td style="text-align: right; font-family: monospace;">{total_amount:,.2f} Kz</td>
            </tr>
        </table>
    </div>

    <div class="section-box">
        <h4>Enquadramento Fiscal e Termos de Garantia</h4>
        <p style="margin: 0; font-size: 11px; color: #475569;">
            {e(tax_note)}
        </p>
    </div>

    <div class="section-box">
        <h4>Condições Comerciais e Bancárias (Aviso 10/2022 BNA / BDA / BFA / BAI)</h4>
        <ul style="margin: 0; padding-left: 18px; font-size: 11px; color: #334155;">
            {terms_li}
        </ul>
    </div>

    <div class="section-box">
        <h4>Coordenadas Bancárias para Liquidação / Crédito Documentário</h4>
        <div class="bank-details">
            <div><strong>Banco:</strong> {e(supplier['bank_name'])}</div>
            <div><strong>IBAN:</strong> {e(supplier['iban'])}</div>
            <div><strong>SWIFT/BIC:</strong> {e(supplier['swift'])}</div>
        </div>
    </div>

    <div class="signatures">
        <div class="sig-block">
            <strong>Pela Direcção Comercial do Fornecedor</strong><br>
            <span style="font-size: 10px; color: #94a3b8;">(Assinatura Autorizada e Carimbo Comercial)</span>
        </div>
        <div class="sig-block">
            <strong>Pelo Promotor / Cliente</strong><br>
            <span style="font-size: 10px; color: #94a3b8;">(Concordância e Submissão ao Banco Financiador)</span>
        </div>
    </div>
</body>
</html>"""
