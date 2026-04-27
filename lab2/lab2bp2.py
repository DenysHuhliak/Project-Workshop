import random
import string
import requests
from azure.identity import DefaultAzureCredential

RG_NAME = "az104-rg2"
LOCATION = "swedencentral"

def get_arm_headers():
    credential = DefaultAzureCredential()
    token = credential.get_token('https://management.azure.com/.default').token
    return {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

def main():
    headers = get_arm_headers()
    base_url = "https://management.azure.com"

    sub_res = requests.get(f"{base_url}/subscriptions?api-version=2020-01-01", headers=headers)
    if sub_res.status_code == 200 and len(sub_res.json().get('value', [])) > 0:
        sub_id = sub_res.json()['value'][0]['subscriptionId']
    else:
        print("Помилка: Підписку не знайдено")
        return

    rg_scope = f"/subscriptions/{sub_id}/resourcegroups/{RG_NAME}"

    random_suffix = ''.join(random.choices(string.ascii_lowercase + string.digits, k=8))
    sa_name = f"store{random_suffix}"
    
    sa_url = f"{base_url}{rg_scope}/providers/Microsoft.Storage/storageAccounts/{sa_name}?api-version=2023-01-01"
    
    sa_payload = {
        "sku": {
            "name": "Standard_LRS"
        },
        "kind": "StorageV2",
        "location": LOCATION
    }

    sa_res = requests.put(sa_url, headers=headers, json=sa_payload)
    
    if sa_res.status_code in [200, 201, 202]:
        sa_get_res = requests.get(sa_url, headers=headers)
        if sa_get_res.status_code == 200:
            assigned_tags = sa_get_res.json().get('tags', {})
            if "Cost Center" not in assigned_tags or assigned_tags["Cost Center"] != "000":
                print("Помилка: Тест політики провалено. Тег не успадкувався.")
    else:
        print(f"Помилка створення Storage Account: {sa_res.text}")

    rg_url = f"{base_url}{rg_scope}?api-version=2021-04-01"
    
    del_res = requests.delete(rg_url, headers=headers)
    
    if del_res.status_code != 409:
        print(f"Помилка: Тест Lock провалено. Очікувався статус 409, але отримано {del_res.status_code}.")

if __name__ == "__main__":
    main()