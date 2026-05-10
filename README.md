# Smart Cart Recommendation System 

A full-stack application that provides real-time product recommendations and dynamic promotions based on Market Basket Analysis.

###  Tech Stack
- **Backend:** Python (FastAPI/Flask), Apache Spark
- **ML Algorithm:** FP-Growth
- **Frontend:** React + Vite, Tailwind CSS
- **DevOps:** Docker, Docker Compose

###  Quick Start
To run the entire stack (Frontend, Backend, Spark) locally, you only need Docker installed:

```bash
docker-compose up --build
```

The app will be available at http://localhost:3000.

###  Features
Real-time basket analysis.

Dynamic discounts based on Lift and Confidence metrics.

Strategy-based promotions (e.g., "Buy X, get Y cheaper").