# GramSathi AI Deployment Guide

This directory contains deployment configurations for GramSathi AI across different environments and platforms.

## Table of Contents

- [Overview](#overview)
- [Local Development](#local-development)
- [AWS Lambda Deployment](#aws-lambda-deployment)
- [Azure Functions Deployment](#azure-functions-deployment)
- [Environment Configuration](#environment-configuration)
- [Monitoring and Logging](#monitoring-and-logging)

## Overview

GramSathi AI supports multiple deployment strategies:

1. **Local Development**: Docker Compose for local testing
2. **AWS Lambda**: Serverless deployment on AWS
3. **Azure Functions**: Serverless deployment on Azure

## Local Development

### Prerequisites

- Docker and Docker Compose
- Python 3.11+
- API keys for speech and AI services

### Setup

1. Copy environment configuration:
```bash
cp .env.example .env
# Edit .env with your API keys
```

2. Start services:
```bash
docker-compose up -d
```

3. Access the application:
- API: http://localhost:8000
- API Docs: http://localhost:8000/docs
- Kibana: http://localhost:5601
- Grafana: http://localhost:3000

4. View logs:
```bash
docker-compose logs -f gramsathi-ai
```

5. Stop services:
```bash
docker-compose down
```

### Development Workflow

```bash
# Rebuild after code changes
docker-compose up -d --build

# Run tests
docker-compose exec gramsathi-ai pytest

# Access shell
docker-compose exec gramsathi-ai bash
```

## AWS Lambda Deployment

### Prerequisites

- AWS CLI configured with credentials
- Serverless Framework: `npm install -g serverless`
- Node.js 18+ for Serverless plugins

### Setup

1. Install Serverless plugins:
```bash
cd deployment/aws
npm install
```

2. Configure AWS SSM parameters:
```bash
# Store secrets in AWS Systems Manager Parameter Store
aws ssm put-parameter \
    --name /gramsathi-ai/dev/mongodb-url \
    --value "your-mongodb-url" \
    --type String

aws ssm put-parameter \
    --name /gramsathi-ai/dev/openai-api-key \
    --value "your-openai-key" \
    --type SecureString
```

3. Deploy:
```bash
# Deploy to dev environment
./deployment/scripts/deploy-aws.sh dev ap-south-1

# Deploy to staging
./deployment/scripts/deploy-aws.sh staging ap-south-1

# Deploy to production
./deployment/scripts/deploy-aws.sh prod ap-south-1
```

### AWS Architecture

- **API Gateway**: HTTP endpoints for voice and text processing
- **Lambda Functions**: Serverless compute for orchestration
- **S3**: Audio file storage with lifecycle policies
- **VPC**: Secure database access
- **CloudWatch**: Logging and monitoring

### Monitoring

```bash
# View function logs
serverless logs -f orchestrator --stage dev --tail

# View metrics
aws cloudwatch get-metric-statistics \
    --namespace AWS/Lambda \
    --metric-name Invocations \
    --dimensions Name=FunctionName,Value=gramsathi-ai-dev-orchestrator \
    --start-time 2024-01-01T00:00:00Z \
    --end-time 2024-01-02T00:00:00Z \
    --period 3600 \
    --statistics Sum
```

## Azure Functions Deployment

### Prerequisites

- Azure CLI: `az login`
- Azure Functions Core Tools v4
- Python 3.11+

### Setup

1. Login to Azure:
```bash
az login
az account set --subscription "your-subscription-id"
```

2. Deploy:
```bash
# Deploy to dev environment
./deployment/scripts/deploy-azure.sh dev centralindia

# Deploy to staging
./deployment/scripts/deploy-azure.sh staging centralindia

# Deploy to production
./deployment/scripts/deploy-azure.sh prod centralindia
```

### Azure Architecture

- **Azure Functions**: Serverless compute
- **Application Insights**: Monitoring and telemetry
- **Azure Storage**: Function app storage and audio files
- **Key Vault**: Secrets management (recommended)

### Monitoring

```bash
# View function logs
az functionapp log tail \
    --name gramsathi-ai-dev \
    --resource-group gramsathi-ai-dev

# View metrics in Application Insights
az monitor app-insights metrics show \
    --app gramsathi-ai-dev \
    --metric requests/count \
    --aggregation count
```

## Environment Configuration

### Configuration Files

- `config/development.env`: Local development settings
- `config/staging.env`: Staging environment settings
- `config/production.env`: Production environment settings

### Environment Variables

#### Application Settings

| Variable | Description | Required |
|----------|-------------|----------|
| `APP_ENVIRONMENT` | Environment name (dev/staging/prod) | Yes |
| `APP_DEBUG` | Enable debug mode | No |
| `APP_API_HOST` | API host address | Yes |
| `APP_API_PORT` | API port number | Yes |

#### Security Settings

| Variable | Description | Required |
|----------|-------------|----------|
| `SECURITY_SECRET_KEY` | Secret key for encryption | Yes |
| `SECURITY_FORCE_HTTPS` | Force HTTPS connections | Yes |
| `SECURITY_CORS_ORIGINS` | Allowed CORS origins | Yes |
| `SECURITY_ANONYMIZE_LOGS` | Anonymize user data in logs | Yes |

#### Database Settings

| Variable | Description | Required |
|----------|-------------|----------|
| `DB_MONGODB_URL` | MongoDB connection string | Yes |
| `DB_REDIS_URL` | Redis connection string | Yes |
| `DB_ELASTICSEARCH_URL` | Elasticsearch URL | Yes |

#### Speech Services

| Variable | Description | Required |
|----------|-------------|----------|
| `SPEECH_GOOGLE_CLOUD_PROJECT_ID` | Google Cloud project ID | Yes |
| `SPEECH_GOOGLE_CLOUD_CREDENTIALS_PATH` | Path to credentials JSON | Yes |
| `SPEECH_AZURE_SPEECH_KEY` | Azure Speech API key | Yes |
| `SPEECH_AZURE_SPEECH_REGION` | Azure region | Yes |

#### AI Services

| Variable | Description | Required |
|----------|-------------|----------|
| `AI_OPENAI_API_KEY` | OpenAI API key | Yes |
| `AI_OPENAI_MODEL` | Model name (gpt-4) | Yes |

### Secrets Management

#### AWS

Use AWS Systems Manager Parameter Store:

```bash
# Store secret
aws ssm put-parameter \
    --name /gramsathi-ai/prod/openai-api-key \
    --value "sk-..." \
    --type SecureString \
    --key-id alias/aws/ssm

# Retrieve secret
aws ssm get-parameter \
    --name /gramsathi-ai/prod/openai-api-key \
    --with-decryption
```

#### Azure

Use Azure Key Vault:

```bash
# Create Key Vault
az keyvault create \
    --name gramsathi-ai-vault \
    --resource-group gramsathi-ai-prod \
    --location centralindia

# Store secret
az keyvault secret set \
    --vault-name gramsathi-ai-vault \
    --name openai-api-key \
    --value "sk-..."

# Grant function app access
az functionapp identity assign \
    --name gramsathi-ai-prod \
    --resource-group gramsathi-ai-prod

az keyvault set-policy \
    --name gramsathi-ai-vault \
    --object-id <function-app-identity> \
    --secret-permissions get list
```

## Monitoring and Logging

### Health Checks

All deployments expose a health check endpoint:

```bash
# Local
curl http://localhost:8000/health

# AWS Lambda
curl https://your-api-gateway-url/health

# Azure Functions
curl https://your-function-app.azurewebsites.net/api/health
```

### Logging

Structured JSON logging is enabled across all environments:

```json
{
  "timestamp": "2024-01-01T12:00:00Z",
  "level": "INFO",
  "service": "gramsathi-ai",
  "function": "orchestrator",
  "message": "Processing voice query",
  "session_id": "abc123",
  "language": "te"
}
```

### Metrics

Key metrics to monitor:

- **Request Rate**: Requests per second
- **Error Rate**: Failed requests percentage
- **Latency**: Response time (p50, p95, p99)
- **Speech Processing Time**: STT/TTS duration
- **AI Response Time**: LLM processing duration
- **Cache Hit Rate**: Redis cache effectiveness

### Alerts

Configure alerts for:

- Error rate > 5%
- Latency p95 > 5 seconds
- Function failures > 10 per minute
- Database connection failures
- API rate limit approaching

## Scaling

### AWS Lambda

- Automatic scaling based on request volume
- Configure reserved concurrency for predictable performance
- Use provisioned concurrency for cold start mitigation

```bash
# Set reserved concurrency
aws lambda put-function-concurrency \
    --function-name gramsathi-ai-prod-orchestrator \
    --reserved-concurrent-executions 100
```

### Azure Functions

- Consumption plan: Automatic scaling
- Premium plan: Pre-warmed instances, VNet integration
- Dedicated plan: Fixed capacity

```bash
# Scale to Premium plan
az functionapp plan create \
    --name gramsathi-ai-premium \
    --resource-group gramsathi-ai-prod \
    --location centralindia \
    --sku EP1 \
    --is-linux
```

## Cost Optimization

### AWS

- Use S3 lifecycle policies for audio file cleanup
- Enable Lambda function optimization
- Use CloudWatch Logs retention policies
- Consider Reserved Capacity for predictable workloads

### Azure

- Use consumption plan for variable workloads
- Enable Application Insights sampling
- Configure storage lifecycle management
- Use Azure Cost Management for tracking

## Troubleshooting

### Common Issues

1. **Cold Start Latency**
   - Use provisioned concurrency (AWS) or pre-warmed instances (Azure)
   - Optimize package size
   - Use Lambda layers for dependencies

2. **Database Connection Timeouts**
   - Increase function timeout
   - Use connection pooling
   - Configure VPC properly (AWS)

3. **API Rate Limits**
   - Implement exponential backoff
   - Use caching for frequent queries
   - Monitor quota usage

4. **Memory Issues**
   - Increase function memory allocation
   - Optimize audio processing
   - Use streaming for large files

### Debug Mode

Enable debug logging:

```bash
# AWS
serverless deploy --stage dev --verbose

# Azure
func azure functionapp publish gramsathi-ai-dev --verbose
```

## Security Best Practices

1. **Secrets Management**: Never commit secrets to version control
2. **HTTPS Only**: Force HTTPS in production
3. **Authentication**: Use API keys or OAuth for function access
4. **Network Security**: Use VPC/VNet for database access
5. **Logging**: Anonymize PII in logs
6. **Encryption**: Enable encryption at rest and in transit
7. **Access Control**: Use IAM roles with least privilege

## Rollback

### AWS

```bash
# List deployments
serverless deploy list --stage prod

# Rollback to previous version
serverless rollback --timestamp <timestamp> --stage prod
```

### Azure

```bash
# List deployment slots
az functionapp deployment slot list \
    --name gramsathi-ai-prod \
    --resource-group gramsathi-ai-prod

# Swap slots
az functionapp deployment slot swap \
    --name gramsathi-ai-prod \
    --resource-group gramsathi-ai-prod \
    --slot staging
```

## Support

For deployment issues:
- Check logs in CloudWatch (AWS) or Application Insights (Azure)
- Review function configuration
- Verify environment variables
- Test health endpoint
- Contact DevOps team
