import requests

BASE_URL = "http://127.0.0.1:5050"

# 1. Login
login_res = requests.post(
    f"{BASE_URL}/api/v1/auth/login",
    json={"email": "admin@viabiliza.africa", "password": "SenhaSegura123"},
)
data_login = login_res.json()
token = data_login.get("access_token") or data_login.get("token") or data_login.get("tokens", {}).get("access_token")
headers = {"Authorization": f"Bearer {token}"}

# 2. Test generate-proforma
payload = {
    "sector": "agricultura",
    "target_budget": 50000000,
    "client_name": "FAZENDA AGRO-TESTE, LDA",
    "client_tax_id": "5000450030",
    "client_address": "Negage, Província do Uíge",
}

res = requests.post(f"{BASE_URL}/api/v1/companies/generate-proforma", headers=headers, json=payload)
print("Status:", res.status_code)
data = res.json()
print("Invoice Number:", data.get("invoice_number"))
print("Total Amount:", data.get("total_amount"))
print("Items count:", len(data.get("items", [])))
for item in data.get("items", []):
    print(" -", item["description"], "| Qtd:", item["quantity"], "| Total:", item["total_price"])

print("\nExtracted structure for wizard:")
print(data.get("extracted", {}))

# Test download-pdf
pdf_res = requests.post(f"{BASE_URL}/api/v1/companies/proforma/download-pdf", headers=headers, json={"html": data.get("html"), "invoice_number": data.get("invoice_number")})
print("\nPDF Download Status:", pdf_res.status_code)
print("PDF length:", len(pdf_res.content), "bytes")
if pdf_res.status_code == 200:
    out_pdf = r"D:\Users\LENOVO\.gemini\antigravity\scratch\viabiliza-africa\factura_proforma_gerada.pdf"
    with open(out_pdf, "wb") as f:
        f.write(pdf_res.content)
    print("Saved PDF to:", out_pdf)
