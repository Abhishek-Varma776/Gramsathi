.PHONY: help dev prod test clean deploy-aws deploy-azure docker-build docker-up docker-down

# Default target
help:
	@echo "GramSathi AI - Deployment Commands"
	@echo ""
	@echo "Local Development:"
	@echo "  make dev              - Start development environment"
	@echo "  make prod             - Start production-like environment"
	@echo "  make test             - Run tests"
	@echo "  make clean            - Clean up containers and volumes"
	@echo ""
	@echo "Docker Commands:"
	@echo "  make docker-build     - Build Docker images"
	@echo "  make docker-up        - Start Docker containers"
	@echo "  make docker-down      - Stop Docker containers"
	@echo "  make docker-logs      - View Docker logs"
	@echo ""
	@echo "Cloud Deployment:"
	@echo "  make deploy-aws       - Deploy to AWS Lambda (dev)"
	@echo "  make deploy-azure     - Deploy to Azure Functions (dev)"
	@echo ""

# Local development
dev:
	@echo "Starting development environment..."
	docker-compose up -d
	@echo "Services started. Access API at http://localhost:8000"
	@echo "API docs at http://localhost:8000/docs"

# Production-like environment
prod:
	@echo "Starting production environment..."
	docker-compose -f docker-compose.yml -f docker-compose.prod.yml up -d
	@echo "Production services started."

# Run tests
test:
	@echo "Running tests..."
	docker-compose exec gramsathi-ai pytest -v

# Clean up
clean:
	@echo "Cleaning up containers and volumes..."
	docker-compose down -v
	@echo "Cleanup complete."

# Docker commands
docker-build:
	@echo "Building Docker images..."
	docker-compose build

docker-up:
	@echo "Starting Docker containers..."
	docker-compose up -d

docker-down:
	@echo "Stopping Docker containers..."
	docker-compose down

docker-logs:
	@echo "Viewing Docker logs..."
	docker-compose logs -f gramsathi-ai

# AWS deployment
deploy-aws:
	@echo "Deploying to AWS Lambda (dev)..."
	chmod +x deployment/scripts/deploy-aws.sh
	./deployment/scripts/deploy-aws.sh dev ap-south-1

deploy-aws-staging:
	@echo "Deploying to AWS Lambda (staging)..."
	chmod +x deployment/scripts/deploy-aws.sh
	./deployment/scripts/deploy-aws.sh staging ap-south-1

deploy-aws-prod:
	@echo "Deploying to AWS Lambda (production)..."
	chmod +x deployment/scripts/deploy-aws.sh
	./deployment/scripts/deploy-aws.sh prod ap-south-1

# Azure deployment
deploy-azure:
	@echo "Deploying to Azure Functions (dev)..."
	chmod +x deployment/scripts/deploy-azure.sh
	./deployment/scripts/deploy-azure.sh dev centralindia

deploy-azure-staging:
	@echo "Deploying to Azure Functions (staging)..."
	chmod +x deployment/scripts/deploy-azure.sh
	./deployment/scripts/deploy-azure.sh staging centralindia

deploy-azure-prod:
	@echo "Deploying to Azure Functions (production)..."
	chmod +x deployment/scripts/deploy-azure.sh
	./deployment/scripts/deploy-azure.sh prod centralindia

# Install dependencies
install:
	@echo "Installing dependencies..."
	pip install -r requirements.txt
	pip install -e .

# Format code
format:
	@echo "Formatting code..."
	black gramsathi_ai tests
	isort gramsathi_ai tests

# Lint code
lint:
	@echo "Linting code..."
	flake8 gramsathi_ai tests
	mypy gramsathi_ai

# Generate documentation
docs:
	@echo "Generating documentation..."
	mkdocs build

# Health check
health:
	@echo "Checking service health..."
	curl -s http://localhost:8000/health | jq .
