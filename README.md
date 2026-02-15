# GramSathi AI

A voice-based multilingual AI assistant designed to provide accessible information about government schemes, education opportunities, skill development programs, and job guidance for Indian communities.

## Features

- **Voice-First Interface**: Optimized for voice interaction to serve low-literacy users
- **Multilingual Support**: Native support for Telugu and Hindi languages
- **Government Services**: Comprehensive information about schemes, jobs, education, and skills
- **Serverless Architecture**: Cloud-native design for high availability and scalability
- **Privacy-Focused**: No storage of personally identifiable information

## Architecture

GramSathi AI follows a serverless, event-driven architecture with the following components:

- **Voice Processing**: Speech-to-text and text-to-speech using Google Cloud and Azure services
- **Language Understanding**: Intent classification and entity extraction
- **AI Reasoning**: Response generation using OpenAI GPT-4 or Azure OpenAI
- **Knowledge Base**: Structured information about government services
- **Conversation Management**: Context-aware multi-turn conversations

## Quick Start

### Prerequisites

- Python 3.9 or higher
- MongoDB (for knowledge base)
- Redis (for caching)
- Elasticsearch (for search)

### Installation

1. Clone the repository:
```bash
git clone https://github.com/gramsathi-ai/gramsathi-ai.git
cd gramsathi-ai
```

2. Install dependencies:
```bash
pip install -r requirements.txt
```

3. Set up environment variables:
```bash
cp .env.example .env
# Edit .env with your API keys and configuration
```

4. Run the application:
```bash
uvicorn gramsathi_ai.api.main:app --reload
```

### Configuration

The application uses environment variables for configuration. Key settings include:

- **Speech Services**: Google Cloud Speech-to-Text, Azure Speech Services
- **AI Services**: OpenAI API, Azure OpenAI, Google Gemini
- **Databases**: MongoDB, Elasticsearch, Redis
- **Security**: Secret keys, HTTPS settings

See `.env.example` for all available configuration options.

## Development

### Running Tests

```bash
# Run all tests
pytest

# Run with coverage
pytest --cov=gramsathi_ai

# Run property-based tests only
pytest -m property

# Run unit tests only
pytest -m unit
```

### Code Quality

```bash
# Format code
black gramsathi_ai tests

# Sort imports
isort gramsathi_ai tests

# Lint code
flake8 gramsathi_ai tests

# Type checking
mypy gramsathi_ai
```

### Pre-commit Hooks

```bash
# Install pre-commit hooks
pre-commit install

# Run hooks manually
pre-commit run --all-files
```

## API Documentation

Once the application is running, visit:
- API Documentation: http://localhost:8000/docs
- Alternative Documentation: http://localhost:8000/redoc

## Project Structure

```
gramsathi_ai/
├── api/                 # API layer (FastAPI endpoints)
├── core/               # Core components (config, logging, interfaces)
├── models/             # Data models (Pydantic schemas)
├── services/           # Service layer (external integrations)
├── utils/              # Utility functions
tests/
├── property_tests/     # Property-based tests
├── unit/              # Unit tests
├── integration/       # Integration tests
```

## Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## Support

For support and questions:
- Create an issue on GitHub
- Contact the development team at team@gramsathi.ai

## Acknowledgments

- Google Cloud Speech Services
- Azure Cognitive Services
- OpenAI for language models
- The open-source community for various libraries and tools