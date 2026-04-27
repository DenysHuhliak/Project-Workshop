import time
import uuid
import requests
from azure.identity import DefaultAzureCredential

MG_NAME = "az104-mg1"
GROUP_NAME = "helpdesk"

def get_tokens():
    credential = DefaultAzureCredential()
    graph_token = credential.get_token('https://graph.microsoft.com/.default').token
    arm_token = credential.get_token('https://management.azure.com/.default').token
    
    graph_headers = {
        'Authorization': f'Bearer {graph_token}',
        'Content-Type': 'application/json'
    }
    
    arm_headers = {
        'Authorization': f'Bearer {arm_token}',
        'Content-Type': 'application/json'
    }
    
    return graph_headers, arm_headers

def main():
    graph_headers, arm_headers = get_tokens()

    group_payload = {
        "displayName": GROUP_NAME,
        "mailEnabled": False,
        "mailNickname": GROUP_NAME,
        "securityEnabled": True
    }
    group_response = requests.post('https://graph.microsoft.com/v1.0/groups', headers=graph_headers, json=group_payload)
    
    if group_response.status_code == 201:
        group_id = group_response.json().get('id')
    elif group_response.status_code == 400 and "already exists" in group_response.text:
        search_response = requests.get(f"https://graph.microsoft.com/v1.0/groups?$filter=mailNickname eq '{GROUP_NAME}'", headers=graph_headers)
        if search_response.status_code == 200 and search_response.json().get('value'):
            group_id = search_response.json()['value'][0]['id']
        else:
            return
    else:
        print(f"Помилка створення групи: {group_response.text}")
        return

    mg_url = f"https://management.azure.com/providers/Microsoft.Management/managementGroups/{MG_NAME}?api-version=2020-05-01"
    mg_payload = {
        "name": MG_NAME,
        "properties": {
            "displayName": MG_NAME
        }
    }
    mg_response = requests.put(mg_url, headers=arm_headers, json=mg_payload)
    
    if mg_response.status_code not in [200, 201, 202]:
        print(f"Помилка створення Management Group: {mg_response.text}")
        return

    assignment_uuid = str(uuid.uuid4())
    vm_contributor_role_id = "/providers/Microsoft.Authorization/roleDefinitions/9980e02c-c2be-4d73-94e8-173b1dc7cf3c"
    
    assign_url = f"https://management.azure.com/providers/Microsoft.Management/managementGroups/{MG_NAME}/providers/Microsoft.Authorization/roleAssignments/{assignment_uuid}?api-version=2022-04-01"
    assign_payload = {
        "properties": {
            "roleDefinitionId": vm_contributor_role_id,
            "principalId": group_id,
            "principalType": "Group"
        }
    }
    
    for attempt in range(10):
        assign_response = requests.put(assign_url, headers=arm_headers, json=assign_payload)
        if assign_response.status_code in [200, 201]:
            break
        time.sleep(10)
    else:
        print(f"Помилка призначення ролі: {assign_response.text}")

    custom_role_uuid = str(uuid.uuid4())
    role_def_url = f"https://management.azure.com/providers/Microsoft.Management/managementGroups/{MG_NAME}/providers/Microsoft.Authorization/roleDefinitions/{custom_role_uuid}?api-version=2022-04-01"
    
    custom_role_payload = {
        "properties": {
            "roleName": "Custom Support Request",
            "description": "A custom contributor role for support requests.",
            "type": "customRole",
            "permissions": [
                {
                    "actions": [
                        "Microsoft.Authorization/*/read",
                        "Microsoft.Insights/alertRules/*",
                        "Microsoft.ResourceHealth/availabilityStatuses/read",
                        "Microsoft.Resources/deployments/*",
                        "Microsoft.Resources/subscriptions/resourceGroups/read",
                        "Microsoft.Support/*"
                    ],
                    "notActions": [
                        "Microsoft.Support/register/action"
                    ],
                    "dataActions": [],
                    "notDataActions": []
                }
            ],
            "assignableScopes": [
                f"/providers/Microsoft.Management/managementGroups/{MG_NAME}"
            ]
        }
    }
    
    for attempt in range(10):
        role_response = requests.put(role_def_url, headers=arm_headers, json=custom_role_payload)
        if role_response.status_code in [200, 201]:
            break
        time.sleep(10)
    else:
        print(f"Помилка створення кастомної ролі: {role_response.text}")

if __name__ == "__main__":
    main()