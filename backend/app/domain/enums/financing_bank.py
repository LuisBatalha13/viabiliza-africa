from enum import Enum





class FinancingBank(str, Enum):

    """Bancos angolanos para financiamento / taxa de desconto do projeto."""



    BFA = "bfa"

    BAI = "bai"

    BIC = "bic"

    ATL = "atl"

    SBA = "sba"

    BPC = "bpc"

    BDA = "bda"

    SOL = "sol"

    BNI = "bni"

    KEVE = "keve"

    BCGA = "bcga"

    BCI = "bci"

    ECONOMICO = "economico"
    # SADC Development Finance Institutions & Regional Commercial Banks
    BDC = "bdc"
    DBSA = "dbsa"
    IDC = "idc"
    DBN = "dbn"
    ZANACO = "zanaco"
    BIM = "bim"
    # Multilateral DFIs
    AFDB = "afdb"
    IFC = "ifc"
    TDB = "tdb"
    # SADC Investment Promotion Agencies
    AIPEX = "aipex"
    NIPDB = "nipdb"
    BITC = "bitc"
    INVESTSA = "investsa"
    ZDA = "zda"
    APIEX = "apiex"



    @classmethod

    def values(cls) -> list[str]:

        return [b.value for b in cls]



    @classmethod

    def is_valid(cls, value: str) -> bool:

        return value in cls.values()



    @property

    def label_pt(self) -> str:

        return {

            FinancingBank.BFA: "Banco de Fomento Angola (BFA)",

            FinancingBank.BAI: "Banco Angolano de Investimentos (BAI)",

            FinancingBank.BIC: "Banco BIC",

            FinancingBank.ATL: "Banco Millennium Atlântico (BMA)",

            FinancingBank.SBA: "Standard Bank Angola (SBA)",

            FinancingBank.BPC: "Banco de Poupança e Crédito (BPC)",

            FinancingBank.BDA: "Banco de Desenvolvimento de Angola (BDA)",

            FinancingBank.SOL: "Banco Sol",

            FinancingBank.BNI: "Banco de Negócios Internacional (BNI)",

            FinancingBank.KEVE: "Banco Keve",

            FinancingBank.BCGA: "Banco Caixa Geral Angola (BCGA)",

            FinancingBank.BCI: "Banco de Comércio e Indústria (BCI)",

            FinancingBank.ECONOMICO: "Banco Económico",
            FinancingBank.BDC: "Botswana Development Corporation (BDC)",
            FinancingBank.DBSA: "Development Bank of Southern Africa (DBSA)",
            FinancingBank.IDC: "Industrial Development Corporation (IDC · ZA)",
            FinancingBank.DBN: "Development Bank of Namibia (DBN)",
            FinancingBank.ZANACO: "Zambia National Commercial Bank (Zanaco)",
            FinancingBank.BIM: "Millennium bim (Moçambique)",
            FinancingBank.AFDB: "Banco Africano de Desenvolvimento (AfDB)",
            FinancingBank.IFC: "International Finance Corporation (IFC · World Bank)",
            FinancingBank.TDB: "Trade and Development Bank (TDB · SADC/COMESA)",
            FinancingBank.AIPEX: "AIPEX (Agência de Investimento · Angola)",
            FinancingBank.NIPDB: "NIPDB (Investment Board · Namíbia)",
            FinancingBank.BITC: "BITC (Investment & Trade · Botswana)",
            FinancingBank.INVESTSA: "InvestSA (Investment Promotion · África do Sul)",
            FinancingBank.ZDA: "ZDA (Zambia Development Agency · Zâmbia)",
            FinancingBank.APIEX: "APIEX (Promoção de Investimentos · Moçambique)",

        }[self]



    @property

    def website(self) -> str:

        return {

            FinancingBank.BFA: "https://www.bfa.ao",

            FinancingBank.BAI: "https://www.bancobai.ao",

            FinancingBank.BIC: "https://www.bancobic.ao",

            FinancingBank.ATL: "https://www.atlantico.ao",

            FinancingBank.SBA: "https://www.standardbank.co.ao",

            FinancingBank.BPC: "https://www.bpc.ao",

            FinancingBank.BDA: "https://www.bda.ao",

            FinancingBank.SOL: "https://www.bancosol.ao",

            FinancingBank.BNI: "https://www.bni.ao",

            FinancingBank.KEVE: "https://www.bancokeve.ao",

            FinancingBank.BCGA: "https://www.caixaangola.ao",

            FinancingBank.BCI: "https://www.bci.ao",

            FinancingBank.ECONOMICO: "https://www.bancoeconomico.ao",
            FinancingBank.BDC: "https://www.bdc.bw",
            FinancingBank.DBSA: "https://www.dbsa.org",
            FinancingBank.IDC: "https://www.idc.co.za",
            FinancingBank.DBN: "https://www.dbn.com.na",
            FinancingBank.ZANACO: "https://www.zanaco.co.zm",
            FinancingBank.BIM: "https://www.millenniumbim.co.mz",
            FinancingBank.AFDB: "https://www.afdb.org",
            FinancingBank.IFC: "https://www.ifc.org",
            FinancingBank.TDB: "https://www.tdbgroup.org",
            FinancingBank.AIPEX: "https://www.aipex.gov.ao",
            FinancingBank.NIPDB: "https://nipdb.com",
            FinancingBank.BITC: "https://www.gobotswana.com",
            FinancingBank.INVESTSA: "https://www.investsa.gov.za",
            FinancingBank.ZDA: "https://www.zda.org.zm",
            FinancingBank.APIEX: "https://www.apiex.gov.mz",

        }[self]



    @property

    def logo_path(self) -> str:

        """Caminho público do logótipo (frontend/public/banks)."""

        return {

            FinancingBank.BFA: "/banks/bfa.svg",

            FinancingBank.BAI: "/banks/bai.svg",

            FinancingBank.BIC: "/banks/bic.svg",

            FinancingBank.ATL: "/banks/atl.png",

            FinancingBank.SBA: "/banks/sba.png",

            FinancingBank.BPC: "/banks/bpc.png",

            FinancingBank.BDA: "/banks/bda.png",

            FinancingBank.SOL: "/banks/sol.svg",

            FinancingBank.BNI: "/banks/bni.svg",

            FinancingBank.KEVE: "/banks/keve.png",

            FinancingBank.BCGA: "/banks/bcga.svg",

            FinancingBank.BCI: "/banks/bci.svg",

            FinancingBank.ECONOMICO: "/banks/economico.svg",
            FinancingBank.BDC: "/banks/bdc.svg",
            FinancingBank.DBSA: "/banks/dbsa.svg",
            FinancingBank.IDC: "/banks/idc.svg",
            FinancingBank.DBN: "/banks/dbn.svg",
            FinancingBank.ZANACO: "/banks/zanaco.svg",
            FinancingBank.BIM: "/banks/bim.svg",
            FinancingBank.AFDB: "/banks/afdb.svg",
            FinancingBank.IFC: "/banks/ifc.svg",
            FinancingBank.TDB: "/banks/tdb.svg",
            FinancingBank.AIPEX: "/banks/aipex.svg",
            FinancingBank.NIPDB: "/banks/nipdb.svg",
            FinancingBank.BITC: "/banks/bitc.svg",
            FinancingBank.INVESTSA: "/banks/investsa.svg",
            FinancingBank.ZDA: "/banks/zda.svg",
            FinancingBank.APIEX: "/banks/apiex.svg",

        }[self]


