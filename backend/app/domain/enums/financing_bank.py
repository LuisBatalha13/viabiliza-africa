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
    # Regional Pan-African Commercial & Development Banks (ZA, NG, KE, RW, EG, SN, CD, TZ)
    FNB_ZA = "fnb_za"
    ABSA = "absa"
    NEDBANK = "nedbank"
    BOI_NG = "boi_ng"
    ACCESS_NG = "access_ng"
    ZENITH_NG = "zenith_ng"
    KCB = "kcb"
    EQUITY_KE = "equity_ke"
    BRD_RW = "brd_rw"
    BK_RW = "bk_rw"
    NBE_EG = "nbe_eg"
    CIB_EG = "cib_eg"
    BOAD = "boad"
    CBAO_SN = "cbao_sn"
    RAWBANK_CD = "rawbank_cd"
    CRDB_TZ = "crdb_tz"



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
            FinancingBank.FNB_ZA: "First National Bank (FNB · África do Sul)",
            FinancingBank.ABSA: "Absa Group (África do Sul / Pan-África)",
            FinancingBank.NEDBANK: "Nedbank Corporate & Investment (África do Sul)",
            FinancingBank.BOI_NG: "Bank of Industry (BOI · Nigéria)",
            FinancingBank.ACCESS_NG: "Access Bank PLC (Nigéria)",
            FinancingBank.ZENITH_NG: "Zenith Bank PLC (Nigéria)",
            FinancingBank.KCB: "KCB Bank Group (Quénia / EAC)",
            FinancingBank.EQUITY_KE: "Equity Bank Group (Quénia / Ruanda / RDC)",
            FinancingBank.BRD_RW: "Development Bank of Rwanda (BRD · Ruanda)",
            FinancingBank.BK_RW: "Bank of Kigali PLC (Ruanda)",
            FinancingBank.NBE_EG: "National Bank of Egypt (NBE · Egipto)",
            FinancingBank.CIB_EG: "Commercial International Bank (CIB · Egipto)",
            FinancingBank.BOAD: "BOAD (Banque Ouest-Africaine de Développement · UEMOA)",
            FinancingBank.CBAO_SN: "CBAO Groupe Attijariwafa (Senegal)",
            FinancingBank.RAWBANK_CD: "Rawbank SA (Rep. Dem. do Congo)",
            FinancingBank.CRDB_TZ: "CRDB Bank PLC (Tanzânia / DRC)",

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
            FinancingBank.FNB_ZA: "https://www.fnb.co.za",
            FinancingBank.ABSA: "https://www.absa.africa",
            FinancingBank.NEDBANK: "https://www.nedbank.co.za",
            FinancingBank.BOI_NG: "https://www.boi.ng",
            FinancingBank.ACCESS_NG: "https://www.accessbankplc.com",
            FinancingBank.ZENITH_NG: "https://www.zenithbank.com",
            FinancingBank.KCB: "https://kcbgroup.com",
            FinancingBank.EQUITY_KE: "https://equitygroupholdings.com",
            FinancingBank.BRD_RW: "https://www.brd.rw",
            FinancingBank.BK_RW: "https://www.bk.rw",
            FinancingBank.NBE_EG: "https://www.nbe.com.eg",
            FinancingBank.CIB_EG: "https://www.cibeg.com",
            FinancingBank.BOAD: "https://www.boad.org",
            FinancingBank.CBAO_SN: "https://www.cbao.sn",
            FinancingBank.RAWBANK_CD: "https://www.rawbank.com",
            FinancingBank.CRDB_TZ: "https://crdbbank.co.tz",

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
            FinancingBank.FNB_ZA: "/banks/fnb_za.svg",
            FinancingBank.ABSA: "/banks/absa.svg",
            FinancingBank.NEDBANK: "/banks/nedbank.svg",
            FinancingBank.BOI_NG: "/banks/boi_ng.svg",
            FinancingBank.ACCESS_NG: "/banks/access_ng.svg",
            FinancingBank.ZENITH_NG: "/banks/zenith_ng.svg",
            FinancingBank.KCB: "/banks/kcb.svg",
            FinancingBank.EQUITY_KE: "/banks/equity_ke.svg",
            FinancingBank.BRD_RW: "/banks/brd_rw.svg",
            FinancingBank.BK_RW: "/banks/bk_rw.svg",
            FinancingBank.NBE_EG: "/banks/nbe_eg.svg",
            FinancingBank.CIB_EG: "/banks/cib_eg.svg",
            FinancingBank.BOAD: "/banks/boad.svg",
            FinancingBank.CBAO_SN: "/banks/cbao_sn.svg",
            FinancingBank.RAWBANK_CD: "/banks/rawbank_cd.svg",
            FinancingBank.CRDB_TZ: "/banks/crdb_tz.svg",

        }[self]


