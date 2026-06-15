# 📦 Inventory & Order Management Platform

Full-stack project — React Frontend + 4 FastAPI Microservices + PostgreSQL

## 🚀 Local లో Run చేయడం (5 minutes)

### Prerequisites
- Docker Desktop installed చేయండి
- Git installed

### Steps

```bash
# 1. Clone చేయండి
git clone https://github.com/YOUR_ORG/inventory-platform.git
cd inventory-platform

# 2. Run చేయండి
docker compose up --build

# 3. Browser లో open చేయండి
# Frontend   → http://localhost:3000
# API Docs   → http://localhost:8001/docs  (Inventory)
#            → http://localhost:8002/docs  (Orders)
#            → http://localhost:8003/docs  (Users)
#            → http://localhost:8004/docs  (Notifications)
```

### Login Credentials
| Email | Password | Role |
|-------|----------|------|
| admin@company.com | Admin@123 | Admin |
| ravi@company.com | Ravi@123 | Operations |
| priya@company.com | Priya@123 | Warehouse |

---

## 📁 Project Structure

```
inventory-platform/
├── frontend/                    # React App (port 3000)
│   └── src/
│       ├── pages/
│       │   ├── LoginPage.js
│       │   ├── DashboardPage.js
│       │   ├── ProductsPage.js
│       │   ├── OrdersPage.js
│       │   └── UsersPage.js
│       ├── components/Layout.js
│       ├── services/api.js      # Axios API calls
│       ├── context/AuthContext.js
│       └── App.js
│
├── microservices/
│   ├── inventory-service/       # Products & Stock (port 8001)
│   │   └── app/main.py
│   ├── order-service/           # Orders (port 8002)
│   │   └── app/main.py
│   ├── user-service/            # Auth + Users (port 8003)
│   │   └── app/main.py
│   └── notification-service/   # Emails (port 8004)
│       └── app/main.py
│
├── k8s/                         # Kubernetes manifests (EKS deploy)
├── argocd/                      # GitOps CD
├── jenkins/Jenkinsfile           # CI pipeline
├── terraform/                   # AWS Infrastructure
├── nginx/nginx.conf             # API Gateway
├── docker-compose.yml           # Local development
└── README.md
```

---

## 🔗 API Endpoints

### Inventory Service (8001)
| Method | URL | What |
|--------|-----|------|
| GET | /products | All products list |
| POST | /products | New product add |
| PATCH | /products/{id} | Update product |
| POST | /stock/adjust | Stock add/remove |

### Order Service (8002)
| Method | URL | What |
|--------|-----|------|
| GET | /orders | All orders |
| POST | /orders | New order |
| PATCH | /orders/{id}/status | Update status |

### User Service (8003)
| Method | URL | What |
|--------|-----|------|
| POST | /auth/login | Login → JWT token |
| GET | /auth/me | My details |
| GET | /users | All users (admin only) |
| POST | /users | Create user (admin only) |

### Notification Service (8004)
| Method | URL | What |
|--------|-----|------|
| POST | /notify | Send notification |
| POST | /notify/low-stock | Low stock alert |

---

## ☸️ Production Deploy (EKS)

```bash
# 1. Terraform — AWS infra create
cd terraform
cp terraform.tfvars.example terraform.tfvars
# Fill your values
terraform init && terraform apply

# 2. Docker images build & push to ECR
AWS_ACCOUNT=your-account-id
REGION=ap-south-1
aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $AWS_ACCOUNT.dkr.ecr.$REGION.amazonaws.com

for svc in inventory-service order-service user-service notification-service; do
  docker build -t $svc ./microservices/$svc
  docker tag $svc:latest $AWS_ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$svc:latest
  docker push $AWS_ACCOUNT.dkr.ecr.$REGION.amazonaws.com/$svc:latest
done

# 3. EKS connect
aws eks update-kubeconfig --name inventory-prod --region $REGION

# 4. Deploy
kubectl apply -f k8s/namespace/
kubectl apply -f k8s/inventory-service/
kubectl apply -f k8s/order-service/
kubectl apply -f k8s/user-service/
kubectl apply -f k8s/notification-service/
kubectl apply -f k8s/ingress/
kubectl apply -f k8s/hpa/

# 5. ArgoCD (GitOps)
kubectl apply -f argocd/applications.yaml
```

---

## 🛠️ Tech Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, React Router, Recharts, Axios |
| Backend | Python 3.11, FastAPI, asyncpg |
| Database | PostgreSQL 15 |
| Container | Docker, Docker Compose |
| Infra | Terraform, AWS EKS, RDS, ECR, S3 |
| CI | Jenkins |
| CD | ArgoCD (GitOps) |
| Monitoring | Prometheus + Grafana |
