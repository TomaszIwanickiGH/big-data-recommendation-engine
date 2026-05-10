# Smart Cart & Big Data Recommendation System 

A sophisticated full-stack application leveraging Big Data tools to provide real-time product recommendations and automated promotional strategies.

## Overview
This project focuses on **Market Basket Analysis (MBA)**, a core technique used in retail to understand customer purchasing patterns. By using the **Apache Spark** framework, the system processes transaction data to discover associations between products and generates dynamic incentives for the user.

It demonstrates a complete **Enterprise-ready** approach: from high-performance data processing to a containerized microservices architecture.

## Tech Stack
- **Big Data Processing:** Apache Spark (Python API)
- **Algorithm:** FP-Growth (Frequent Pattern Mining)
- **Backend:** Python (FastAPI)
- **Frontend:** React + Vite, Tailwind CSS
- **DevOps:** Docker, Docker Compose

## Key Features & Logic
- **Advanced Metrics:** Uses **Lift** and **Confidence** to ensure high-quality recommendations.
- **Dynamic Promotions:** Automatically generates "Combo" offers (e.g., *Buy X, get Y -20%*) based on association strength.
- **Microservices Architecture:** Frontend, Backend, and Spark services are isolated and orchestrated via Docker.
- **Real-time Engine:** The system reacts instantly to every product added to the cart.

##  Quick Start
You don't need to install Spark or Python locally. The entire environment is containerized.

### Prerequisites
- [Docker Desktop](https://www.docker.com/products/docker-desktop/) installed and running.

### Installation & Running
1. Clone the repository:
   ```bash
   git clone https://github.com/TomaszIwanickiGH/big-data-recommendation-engine
   cd big-data-recommendation-engine
2. Build the Docker image:
   ```bash
   docker-compose up --build
3. Access the application:
   ```bash
   http://localhost:3000
