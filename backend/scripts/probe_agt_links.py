import requests, re, urllib3
urllib3.disable_warnings()

headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'}

for url in ['https://agt.minfin.gov.ao', 'https://servicos.minfin.gov.ao']:
    try:
        r = requests.get(url, headers=headers, verify=False, timeout=10)
        links = re.findall(r'href=[\'"]([^\'"]*(?:nif|contribuinte|consulta)[^\'"]*)[\'"]', r.text, re.I)
        print(url, 'links found:', len(links))
        for l in links[:15]:
            print('  ->', l)
    except Exception as e:
        print(url, 'error:', e)
