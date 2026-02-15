#!/bin/bash
# Deploy GramSathi AI to AWS Lambda using Serverless Framework

set -e

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Configuration
STAGE=${1:-dev}
REGION=${2:-ap-south-1}

echo -e "${GREEN}Deploying GramSathi AI to AWS Lambda${NC}"
echo -e "Stage: ${YELLOW}${STAGE}${NC}"
echo -e "Region: ${YELLOW}${REGION}${NC}"

# Check prerequisites
echo -e "\n${GREEN}Checking prerequisites...${NC}"

if ! command -v serverless &> /dev/null; then
    echo -e "${RED}Error: Serverless Framework not found${NC}"
    echo "Install with: npm install -g serverless"
    exit 1
fi

if ! command -v aws &> /dev/null; then
    echo -e "${RED}Error: AWS CLI not found${NC}"
    echo "Install from: https://aws.amazon.com/cli/"
    exit 1
fi

# Check AWS credentials
if ! aws sts get-caller-identity &> /dev/null; then
    echo -e "${RED}Error: AWS credentials not configured${NC}"
    echo "Configure with: aws configure"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites check passed${NC}"

# Install Serverless plugins
echo -e "\n${GREEN}Installing Serverless plugins...${NC}"
cd deployment/aws
npm install --save-dev serverless-python-requirements serverless-offline

# Package application
echo -e "\n${GREEN}Packaging application...${NC}"
cd ../..
pip install -r requirements.txt

# Deploy to AWS
echo -e "\n${GREEN}Deploying to AWS Lambda...${NC}"
cd deployment/aws
serverless deploy --stage ${STAGE} --region ${REGION} --verbose

# Get deployment info
echo -e "\n${GREEN}Deployment complete!${NC}"
serverless info --stage ${STAGE} --region ${REGION}

# Test health endpoint
echo -e "\n${GREEN}Testing health endpoint...${NC}"
HEALTH_URL=$(serverless info --stage ${STAGE} --region ${REGION} | grep "GET - " | grep "health" | awk '{print $3}')
if [ ! -z "$HEALTH_URL" ]; then
    curl -s ${HEALTH_URL} | jq .
else
    echo -e "${YELLOW}Could not extract health endpoint URL${NC}"
fi

echo -e "\n${GREEN}Deployment successful!${NC}"
echo -e "View logs with: ${YELLOW}serverless logs -f orchestrator --stage ${STAGE} --region ${REGION}${NC}"
