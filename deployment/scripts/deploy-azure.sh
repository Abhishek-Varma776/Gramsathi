#!/bin/bash
# Deploy GramSathi AI to Azure Functions

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
ENVIRONMENT=${1:-dev}
RESOURCE_GROUP="gramsathi-ai-${ENVIRONMENT}"
FUNCTION_APP_NAME="gramsathi-ai-${ENVIRONMENT}"
STORAGE_ACCOUNT="gramsathiai${ENVIRONMENT}"
LOCATION=${2:-centralindia}

echo -e "${GREEN}Deploying GramSathi AI to Azure Functions${NC}"
echo -e "Environment: ${YELLOW}${ENVIRONMENT}${NC}"
echo -e "Location: ${YELLOW}${LOCATION}${NC}"

# Check prerequisites
echo -e "\n${GREEN}Checking prerequisites...${NC}"

if ! command -v az &> /dev/null; then
    echo -e "${RED}Error: Azure CLI not found${NC}"
    echo "Install from: https://docs.microsoft.com/en-us/cli/azure/install-azure-cli"
    exit 1
fi

if ! command -v func &> /dev/null; then
    echo -e "${RED}Error: Azure Functions Core Tools not found${NC}"
    echo "Install from: https://docs.microsoft.com/en-us/azure/azure-functions/functions-run-local"
    exit 1
fi

# Check Azure login
if ! az account show &> /dev/null; then
    echo -e "${RED}Error: Not logged in to Azure${NC}"
    echo "Login with: az login"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites check passed${NC}"

# Create resource group
echo -e "\n${GREEN}Creating resource group...${NC}"
az group create \
    --name ${RESOURCE_GROUP} \
    --location ${LOCATION}

# Create storage account
echo -e "\n${GREEN}Creating storage account...${NC}"
az storage account create \
    --name ${STORAGE_ACCOUNT} \
    --resource-group ${RESOURCE_GROUP} \
    --location ${LOCATION} \
    --sku Standard_LRS

# Create function app
echo -e "\n${GREEN}Creating function app...${NC}"
az functionapp create \
    --name ${FUNCTION_APP_NAME} \
    --resource-group ${RESOURCE_GROUP} \
    --storage-account ${STORAGE_ACCOUNT} \
    --consumption-plan-location ${LOCATION} \
    --runtime python \
    --runtime-version 3.11 \
    --functions-version 4 \
    --os-type Linux

# Configure application settings
echo -e "\n${GREEN}Configuring application settings...${NC}"
az functionapp config appsettings set \
    --name ${FUNCTION_APP_NAME} \
    --resource-group ${RESOURCE_GROUP} \
    --settings @deployment/config/${ENVIRONMENT}.env

# Deploy function app
echo -e "\n${GREEN}Deploying function app...${NC}"
cd deployment/azure
func azure functionapp publish ${FUNCTION_APP_NAME} --python

# Get function app URL
echo -e "\n${GREEN}Deployment complete!${NC}"
FUNCTION_URL=$(az functionapp show \
    --name ${FUNCTION_APP_NAME} \
    --resource-group ${RESOURCE_GROUP} \
    --query "defaultHostName" -o tsv)

echo -e "Function App URL: ${YELLOW}https://${FUNCTION_URL}${NC}"

# Test health endpoint
echo -e "\n${GREEN}Testing health endpoint...${NC}"
curl -s "https://${FUNCTION_URL}/api/health" | jq .

echo -e "\n${GREEN}Deployment successful!${NC}"
echo -e "View logs with: ${YELLOW}az functionapp log tail --name ${FUNCTION_APP_NAME} --resource-group ${RESOURCE_GROUP}${NC}"
