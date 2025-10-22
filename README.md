# Skill Selector and Search

A comprehensive solution for skill management, assessment, and discovery.

## Components

| Component        | Description                                                                                                                                      | Link                                               |
|------------------|--------------------------------------------------------------------------------------------------------------------------------------------------|----------------------------------------------------|
| Skill Selector   | An interactive web application for users to self-assess their skills across a hierarchical taxonomy. Users can rate their proficiency levels and save their skill profiles. | [Read more](skill-selector/README-skill-selector.md) |
| Skill Embeddings | Generates semantic embeddings for hierarchical skills using AWS Bedrock and uploads them to AWS S3 Vector Index for semantic search capabilities. | [Read more](skill-embeddings/README-skill-embeddings.md) |
| Skill Search     | A full-stack web application for finding users by skills using natural language semantic search. Features intelligent ranking algorithms and real-time search capabilities. | [Read more](skill-search/README-skill-search.md)   |

## Getting Started

The easiest way to set up and deploy the project is using the interactive setup script:

```bash
./project-setup.sh
```

This script provides a menu-driven interface to:
- Deploy individual components
- Configure AWS resources
- Manage the entire solution lifecycle

Follow the on-screen prompts to deploy the components you need.

## Prerequisites

- AWS Account with appropriate permissions
- AWS CLI configured with profiles
- Python 3.8+ (for embeddings and search backend)
- Node.js 14+ (for search frontend)
- Docker (for skill search deployment)

For detailed prerequisites and configuration for each component, refer to their respective README files.

## Productionisation

The following sections provide a comprehensive implementation plan for productionising the Skills Selector and Search application. The plan covers all infrastructure, application, and operational changes required to deploy a production-ready solution.

Each section below is documented in a separate file for detailed implementation guidance:

1. [Executive Summary](./docs/01-executive-summary.md)
2. [Architecture Overview](./docs/02-architecture-overview.md)
3. [Data Model Specifications](./docs/03-data-model-specifications.md)
4. [API Specification](./docs/04-api-specification.md)
5. [Infrastructure Specifications](./docs/05-infrastructure-specifications.md)
6. [Backend Application Implementation](./docs/06-backend-application-implementation.md)
7. [Frontend Application Implementation](./docs/07-frontend-application-implementation.md)
8. [CI/CD Pipeline Setup](./docs/08-cicd-pipeline-setup.md)
9. [Phased Implementation Plan](./docs/09-phased-implementation-plan.md)
10. [Operational Runbooks](./docs/10-operational-runbooks.md)
11. [Cost Forecast](./docs/11-cost-forecast.md)