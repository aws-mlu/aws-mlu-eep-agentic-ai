# Agentic AI Learning Path
## A Comprehensive Learning Path for Agentic AI with Amazon Bedrock

Modular curriculum content designed to teach the fundamentals and applications of Agentic AI, from core concepts to hands-on building with AI agents. Created by the AWS Machine Learning University (MLU) team, this repository provides content needed to learn or teach a complete Agentic AI course.

## ⚠️ Disclaimer

This repository is educational material provided as-is for learning and teaching purposes. Labs and example code should not be deployed to production environments or used to process sensitive data without independent review. Any credentials, API keys, or personal data in this repository are synthetic and exist solely for educational demonstration. When running labs, we recommend any IAM credentials scoped to the minimum permissions required as needed - avoid using broad or administrative access. Additionally, we recommend always pulling the latest version to ensure you have the most current content and fixes.

## Who Is This For?

- **Students and self-learners** looking to understand and build with Agentic AI
- **Faculty members** at institutions adopting this curriculum — each module includes faculty support materials (design docs and embark guides) to help you prepare and deliver the content

## Curriculum Content Overview

The program is organized into five progressive modules:

| Module | Topic | Description |
| --- | --- | --- |
| 1 | **Agentic AI Essentials** | Core concepts and foundations of Agentic AI |
| 2 | **Agentic AI Applications** | Building practical AI agent applications using tools like Strands Agents SDK, Amazon Bedrock, and guardrails |
| 3 | **Multi-agent Collaboration** | Designing systems where multiple AI agents work together |
| 4 | **Agentic RAG** | Retrieval-Augmented Generation in agentic architectures |
| 5 | **Coding with Agents** | End-to-end project building with agentic AI tools and workflows |

## Repository Structure

Each module follows a consistent layout:

```
Module N - <Topic>/
├── Lesson/              # Slide decks (.pptx) for lectures
├── Labs/
│   ├── code-free/       # No-code labs
│   │   └── Quick/       # Code-free lab using Amazon Quick
│   └── code-based/      # Coding labs
│       ├── SageMaker/   # Jupyter notebooks for Amazon SageMaker
│       └── Kiro/        # Spec-driven labs using Kiro IDE
└── Faculty Support/     # Design docs and embark guides for instructors
Lab Support/             # Setup guides for Amazon Quick and Kiro lab environments

```

## Lab Environments

Labs are offered in multiple formats to accommodate different skill levels and environments:

### Code-Free Labs

Step-by-step guides using Amazon Quick — no programming required. Each includes a setup guide and hands-on walkthrough with example outputs.

### Code-Based Labs (SageMaker)

Jupyter notebooks designed to run on Amazon SageMaker. For example:

- **Module 2 (Agentic AI Applications)**: comparing agent vs. non-agent approaches, building agents with the Strands Agents SDK, and implementing guardrails for AI agents
- **Module 3 (Multi-agent Collaboration)**: building specialized agents and composing them with multi-agent orchestration patterns
- **Module 4 (Agentic RAG)**: building a vector database for Agentic RAG and overcoming semantic search limitations 
- **Module 5 (Coding with Agents)**: building agents on Amazon Bedrock AgentCore and equipping them with reusable agent skills (e.g., a returns-policy skill and a technical-troubleshooting skill)

### Code-Based Labs (Kiro)

Spec-driven development labs using Kiro IDE. These labs walk through building a full application using structured requirements, design documents, and implementation task lists. For example, Module 2 builds a Study Plan Assistant, and Module 5 extends into a larger agentic project with its own set of spec/project docs. Modules 3 and 4 include Kiro hands-on guides that apply spec-driven development to multi-agent orchestration and Agentic RAG scenarios respectively.

## Getting Started

### For Students / Self-Learners

1. Start with **Module 1** to build foundational understanding
2. Progress sequentially — each module builds on the previous one
3. Choose the lab format that fits your experience:
   - New to coding? Start with the **code-free** labs
   - Comfortable with Python? Use the **SageMaker** notebooks
   - Want to try spec-driven development? Use the **Kiro** labs

### For Faculty Members

Each module includes a `Faculty Support/` folder containing:

- **Design Document** — learning objectives, module structure, and pedagogical approach
- **Embark Guide** — step-by-step facilitation guide for delivering the module

The repository contains a `Lab Support/` folder containing the setup guide for both Amazon Quick and Kiro lab environments.

We recommend reviewing these materials before the first session. The labs include example outputs you can use as reference when guiding students.

## Prerequisites

- An AWS account with access to Amazon Bedrock (for code-based labs)
- For SageMaker labs: a SageMaker notebook instance or SageMaker Studio
- For Kiro labs: [Kiro IDE](https://kiro.dev) installed
- For code-free labs: access to Amazon Quick
- Basic familiarity with AI/ML concepts is helpful but not required for Module 1

**Note**: The Jupyter notebooks will run anywhere you have Jupyter correctly configured, however the notebooks in this repo are tested to run on Amazon SageMaker using the `Python 3 (ipykernel)` kernel and `SageMaker Studio Image Distribution 4.3.0`.

## Key Technologies

- [Amazon Bedrock](https://aws.amazon.com/bedrock/) — foundation models and AI agents
- [Strands Agents SDK](https://github.com/strands-agents/sdk-python) — open-source SDK for building AI agents
- [Amazon SageMaker](https://aws.amazon.com/sagemaker/) — ML development environment
- [Kiro](https://kiro.dev) — AI-powered IDE with spec-driven development
- [Amazon Quick](https://aws.amazon.com/quick/) — generative AI assistant

## Setup

Clone this repository and navigate to the module you want to work on:

```bash
git clone <repository-url>
cd aws-mlu-eep-agentic-ai
```

### Environment Requirements

__For code-based Jupyter labs__

✅ Python 3.12+
✅ Jupyter Notebook environment
✅ AWS CLI configured with appropriate credentials
✅ Amazon Bedrock access
✅ Required Python packages (specified within the notebooks)

__For code-based Kiro labs__

✅ Kiro IDE installed on your local machine
✅ AWS credentials with Amazon Bedrock access

__For code-free Quick labs__

✅ An Amazon Quick account
✅ A web browser (Chrome, Edge, or Firefox)

**Note:** If you are running this lab as part of the AWS MLU course hands-on, your faculty may provide the proper credentials and setup for running this lab.

## License

- **Documentation and educational content** is licensed under [Creative Commons Attribution-ShareAlike 4.0 International](LICENSE) (CC-BY-SA-4.0).
- **Sample code** is licensed under [MIT-0](LICENSE-SAMPLECODE) — see the [LICENSE-SUMMARY](LICENSE-SUMMARY) for details.

