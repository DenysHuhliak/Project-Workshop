import subprocess
import sys

def run_command(command):
    result = subprocess.run(command, shell=True, capture_output=True, text=True)
    if result.returncode != 0:
        print(f"Помилка: {result.stderr}")
        sys.exit(1)

def main():
    rg_name = "az104-rg8"
    location = "swedencentral"
    admin_user = "localadmin"
    admin_pass = "mFOC^.Yu9-;t4=K-"
    image_urn = "MicrosoftWindowsServer:WindowsServer:2025-datacenter-g2:latest"

    run_command(f"az network nsg create -g {rg_name} -n vmss1-nsg -l {location}")
    
    run_command(f"az network nsg rule create -g {rg_name} --nsg-name vmss1-nsg -n allow-http --priority 1010 --destination-port-ranges 80 --protocol Tcp --access Allow")

    run_command(f"az network vnet create -g {rg_name} -n vmss-vnet --address-prefix 10.82.0.0/20 --subnet-name subnet0 --subnet-prefix 10.82.0.0/24 --network-security-group vmss1-nsg -l {location}")

    run_command(f"az vmss create -g {rg_name} -n vmss1 --image {image_urn} --vm-sku Standard_D2s_v3 --zones 1 2 3 --admin-username {admin_user} --admin-password \"{admin_pass}\" --vnet-name vmss-vnet --subnet subnet0 --lb vmss-lb --instance-count 2 --upgrade-policy-mode manual -l {location}")

    run_command(f"az monitor autoscale create -g {rg_name} -n vmss1-autoscale --resource vmss1 --resource-type Microsoft.Compute/virtualMachineScaleSets --min-count 2 --max-count 10 --count 2 -l {location}")

    run_command(f"az monitor autoscale rule create -g {rg_name} --autoscale-name vmss1-autoscale --scale out 1 --condition \"Percentage CPU > 70 avg 10m\"")

    run_command(f"az monitor autoscale rule create -g {rg_name} --autoscale-name vmss1-autoscale --scale in 1 --condition \"Percentage CPU < 30 avg 10m\"")

if __name__ == "__main__":
    main()