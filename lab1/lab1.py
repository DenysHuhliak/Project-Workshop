import time
import requests
from azure.identity import DefaultAzureCredential

DOMAIN = "denisgugliakgmail.onmicrosoft.com" 
GUEST_EMAIL = "denys.huhliak.23@pnu.edu.ua"

def get_graph_headers():
    credential = DefaultAzureCredential()
    token = credential.get_token('https://graph.microsoft.com/.default').token
    return {
        'Authorization': f'Bearer {token}',
        'Content-Type': 'application/json'
    }

def main():
    headers = get_graph_headers()

    me_response = requests.get('https://graph.microsoft.com/v1.0/me', headers=headers)
    admin_id = None
    if me_response.status_code == 200:
        admin_id = me_response.json().get('id')
    else:
        print("Не вдалося отримати ID автоматично.")

    user_payload = {
        "accountEnabled": True,
        "displayName": "az104-user1",
        "mailNickname": "az104-user1",
        "userPrincipalName": f"az104-user1@{DOMAIN}",
        "passwordProfile": {
            "forceChangePasswordNextSignIn": False,
            "password": "StrongP@ssw0rd2026!"
        },
        "jobTitle": "IT Lab Administrator",
        "department": "IT", 
        "usageLocation": "US"
    }
    
    response = requests.post('https://graph.microsoft.com/v1.0/users', headers=headers, json=user_payload)
    if response.status_code == 201:
        user1_id = response.json().get('id')
    else:
        print(f"Помилка створення: {response.text}")
        return

    invite_payload = {
        "invitedUserEmailAddress": GUEST_EMAIL,
        "inviteRedirectUrl": "https://portal.azure.com",
        "sendInvitationMessage": True
    }
    
    response = requests.post('https://graph.microsoft.com/v1.0/invitations', headers=headers, json=invite_payload)
    if response.status_code == 201:
        guest_id = response.json().get('invitedUser', {}).get('id')
        
        guest_update_payload = {
            "jobTitle": "IT Lab Administrator",
            "department": "IT",
            "usageLocation": "US"
        }
        
        for attempt in range(10):
            patch_response = requests.patch(f'https://graph.microsoft.com/v1.0/users/{guest_id}', headers=headers, json=guest_update_payload)
            if patch_response.status_code == 204:
                break
            time.sleep(5)
        else:
            print(f"Помилка оновлення властивостей гостя: {patch_response.text}")

    else:
        print(f"Помилка запрошення: {response.text}")
        return

    group_payload = {
        "displayName": "IT Lab Administrators",
        "mailEnabled": False,
        "mailNickname": "ITLabAdmins",
        "securityEnabled": True
    }
    
    response = requests.post('https://graph.microsoft.com/v1.0/groups', headers=headers, json=group_payload)
    if response.status_code == 201:
        group_id = response.json().get('id')
    else:
        print(f"Помилка створення групи: {response.text}")
        return

    print("Зачекайте, синхронізація об'єктів у Microsoft Entra ID...")
    
    if admin_id:
        owner_payload = {"@odata.id": f"https://graph.microsoft.com/v1.0/users/{admin_id}"}
        for attempt in range(10):
            req_owner = requests.post(f'https://graph.microsoft.com/v1.0/groups/{group_id}/owners/$ref', headers=headers, json=owner_payload)
            if req_owner.status_code == 204:
                break
            time.sleep(5)
        else:
            print(f"Помилка призначення власника: {req_owner.text}")

    member_payload = {"@odata.id": f"https://graph.microsoft.com/v1.0/users/{user1_id}"}
    for attempt in range(10):
        req1 = requests.post(f'https://graph.microsoft.com/v1.0/groups/{group_id}/members/$ref', headers=headers, json=member_payload)
        if req1.status_code == 204:
            break
        time.sleep(5)
    else:
        print(f"Помилка додавання User1: {req1.text}")
    
    guest_payload = {"@odata.id": f"https://graph.microsoft.com/v1.0/users/{guest_id}"}
    for attempt in range(10):
        req2 = requests.post(f'https://graph.microsoft.com/v1.0/groups/{group_id}/members/$ref', headers=headers, json=guest_payload)
        if req2.status_code == 204:
            break
        time.sleep(5)
    else:
        print(f"Помилка додавання Guest: {req2.text}")

if __name__ == "__main__":
    main()