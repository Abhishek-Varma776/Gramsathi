# GramSathi AI Deployment Checklist

Use this checklist to ensure all steps are completed before deploying to production.

## Pre-Deployment

### Code Quality
- [ ] All tests passing (unit, integration, property-based)
- [ ] Code coverage > 80%
- [ ] No critical security vulnerabilities
- [ ] Code reviewed and approved
- [ ] Documentation updated

### Configuration
- [ ] Environment variables configured for target environment
- [ ] Secrets stored in secure vault (AWS SSM/Azure Key Vault)
- [ ] API keys and credentials validated
- [ ] Database connection strings verified
- [ ] CORS origins configured correctly

### Infrastructure
- [ ] Database instances provisioned and accessible
- [ ] Redis cache configured
- [ ] Elasticsearch cluster ready
- [ ] VPC/VNet configured (if applicable)
- [ ] Security groups/firewall rules set up
- [ ] SSL certificates obtained and configured

### External Services
- [ ] Google Cloud Speech API enabled and quota verified
- [ ] Azure Speech Services configured (fallback)
- [ ] OpenAI API key valid and quota checked
- [ ] Rate limits understood and configured

## Deployment Steps

### AWS Lambda Deployment

#### Pre-Deployment
- [ ] AWS CLI configured with correct credentials
- [ ] Serverless Framework installed
- [ ] Node.js dependencies installed (`cd deployment/aws && npm install`)
- [ ] Python dependencies packaged
- [ ] SSM parameters created for all secrets

#### Deployment
- [ ] Run deployment script: `./deployment/scripts/deploy-aws.sh <stage> <region>`
- [ ] Verify deployment success in CloudFormation console
- [ ] Check Lambda function logs in CloudWatch
- [ ] Test health endpoint
- [ ] Test voice processing endpoint
- [ ] Test text processing endpoint

#### Post-Deployment
- [ ] Configure CloudWatch alarms
- [ ] Set up Lambda reserved concurrency (if needed)
- [ ] Configure API Gateway custom domain (if applicable)
- [ ] Update DNS records
- [ ] Enable X-Ray tracing (optional)

### Azure Functions Deployment

#### Pre-Deployment
- [ ] Azure CLI installed and logged in
- [ ] Azure Functions Core Tools installed
- [ ] Resource group created
- [ ] Storage account created
- [ ] Application Insights configured

#### Deployment
- [ ] Run deployment script: `./deployment/scripts/deploy-azure.sh <env> <location>`
- [ ] Verify deployment in Azure Portal
- [ ] Check function logs in Application Insights
- [ ] Test health endpoint
- [ ] Test voice processing endpoint
- [ ] Test text processing endpoint

#### Post-Deployment
- [ ] Configure Application Insights alerts
- [ ] Set up custom domain (if applicable)
- [ ] Configure deployment slots for staging
- [ ] Enable managed identity for Key Vault access
- [ ] Configure auto-scaling rules

### Docker Deployment

#### Pre-Deployment
- [ ] Docker and Docker Compose installed
- [ ] Environment file configured (`.env`)
- [ ] SSL certificates placed in `certs/` directory
- [ ] Persistent volumes configured

#### Deployment
- [ ] Build images: `docker-compose build`
- [ ] Start services: `docker-compose up -d`
- [ ] Verify all containers running: `docker-compose ps`
- [ ] Check logs: `docker-compose logs -f`
- [ ] Test health endpoint
- [ ] Test API endpoints

#### Post-Deployment
- [ ] Configure log rotation
- [ ] Set up backup for volumes
- [ ] Configure monitoring with Prometheus/Grafana
- [ ] Set up reverse proxy (Nginx/Traefik)
- [ ] Configure firewall rules

## Post-Deployment Verification

### Functional Testing
- [ ] Health check endpoint returns 200 OK
- [ ] Voice input processing works end-to-end
- [ ] Text input processing works end-to-end
- [ ] Speech-to-text conversion accurate
- [ ] Text-to-speech conversion working
- [ ] Language detection functioning (Telugu/Hindi)
- [ ] Intent classification accurate
- [ ] Knowledge base queries returning results
- [ ] AI responses appropriate and helpful
- [ ] Error handling working correctly
- [ ] Fallback mechanisms functioning

### Performance Testing
- [ ] Response time < 5 seconds for typical queries
- [ ] System handles expected load
- [ ] Database queries optimized
- [ ] Cache hit rate acceptable (> 70%)
- [ ] No memory leaks detected
- [ ] CPU usage within limits

### Security Testing
- [ ] HTTPS enforced in production
- [ ] Authentication working correctly
- [ ] Authorization rules enforced
- [ ] No PII in logs
- [ ] Secrets not exposed in responses
- [ ] Rate limiting functioning
- [ ] CORS configured correctly
- [ ] Security headers present

### Monitoring Setup
- [ ] Application logs flowing to centralized logging
- [ ] Metrics being collected
- [ ] Dashboards created and accessible
- [ ] Alerts configured and tested
- [ ] On-call rotation set up
- [ ] Runbooks documented

## Rollback Plan

### Preparation
- [ ] Previous version tagged in Git
- [ ] Rollback procedure documented
- [ ] Database migration rollback tested (if applicable)
- [ ] Rollback window identified

### AWS Lambda Rollback
```bash
# List previous deployments
serverless deploy list --stage prod

# Rollback to specific timestamp
serverless rollback --timestamp <timestamp> --stage prod
```

### Azure Functions Rollback
```bash
# Swap deployment slots
az functionapp deployment slot swap \
  --name gramsathi-ai-prod \
  --resource-group gramsathi-ai-prod \
  --slot staging
```

### Docker Rollback
```bash
# Pull previous image version
docker pull gramsathi-ai:previous-tag

# Update docker-compose.yml with previous tag
# Restart services
docker-compose up -d
```

## Post-Deployment Monitoring

### First Hour
- [ ] Monitor error rates every 5 minutes
- [ ] Check response times
- [ ] Verify no spike in errors
- [ ] Monitor resource usage
- [ ] Check external API calls succeeding

### First Day
- [ ] Review all alerts
- [ ] Check daily metrics
- [ ] Analyze user feedback
- [ ] Review logs for errors
- [ ] Verify data integrity

### First Week
- [ ] Weekly metrics review
- [ ] Cost analysis
- [ ] Performance optimization opportunities
- [ ] User feedback analysis
- [ ] Plan improvements

## Troubleshooting

### Common Issues

**Issue: High latency**
- Check database connection pool
- Verify external API response times
- Review cache hit rates
- Check network latency

**Issue: High error rate**
- Review application logs
- Check external service status
- Verify configuration
- Check resource limits

**Issue: Memory issues**
- Review memory usage trends
- Check for memory leaks
- Optimize audio processing
- Increase function memory

**Issue: Database connection failures**
- Verify connection string
- Check network connectivity
- Review connection pool settings
- Verify credentials

## Sign-Off

### Development Team
- [ ] Lead Developer: _________________ Date: _______
- [ ] QA Lead: _________________ Date: _______

### Operations Team
- [ ] DevOps Engineer: _________________ Date: _______
- [ ] SRE: _________________ Date: _______

### Management
- [ ] Product Manager: _________________ Date: _______
- [ ] Technical Lead: _________________ Date: _______

## Notes

Additional notes and observations:

---

**Deployment Date:** _________________

**Deployed By:** _________________

**Version:** _________________

**Environment:** _________________
