#!/bin/bash
# ─────────────────────────────────────────────────────────
# deploy.sh — Full Production Deploy Script
# Usage: bash scripts/deploy.sh
# ─────────────────────────────────────────────────────────
set -e
G='\033[0;32m'; Y='\033[1;33m'; R='\033[0;31m'; N='\033[0m'
log() { echo -e "${G}[OK]${N} $1"; }
warn(){ echo -e "${Y}[!!]${N} $1"; }
err() { echo -e "${R}[ERR]${N} $1"; exit 1; }

REGION="ap-south-1"
CLUSTER="inventory-prod"
ACCOUNT=$(aws sts get-caller-identity --query Account --output text)
ECR="${ACCOUNT}.dkr.ecr.${REGION}.amazonaws.com"
SVCS=(inventory-service order-service user-service notification-service)

echo "╔══════════════════════════════════════╗"
echo "║  Inventory Platform — Deploy         ║"
echo "║  Account: ${ACCOUNT}       ║"
echo "╚══════════════════════════════════════╝"

step1() {
  log "STEP 1: Terraform"
  cd terraform
  [ ! -f terraform.tfvars ] && err "terraform.tfvars లేదు! example నుండి copy చేయండి"
  terraform init && terraform validate
  terraform plan -out=tfplan
  read -p "Apply? (yes/no): " C
  [ "$C" = "yes" ] && terraform apply tfplan || warn "Skipped"
  cd ..
}

step2() {
  log "STEP 2: EKS kubeconfig"
  aws eks update-kubeconfig --name $CLUSTER --region $REGION
  kubectl cluster-info
}

step3() {
  log "STEP 3: ECR push"
  aws ecr get-login-password --region $REGION | docker login --username AWS --password-stdin $ECR
  for S in "${SVCS[@]}"; do
    log "Building $S..."
    docker build -t $S:latest ./microservices/$S
    docker tag $S:latest $ECR/$S:latest
    docker push $ECR/$S:latest
    sed -i "s|YOUR_ACCOUNT_ID|${ACCOUNT}|g" k8s/$S/deployment.yaml
    log "$S pushed ✅"
  done
}

step4() {
  log "STEP 4: ArgoCD install"
  kubectl create namespace argocd --dry-run=client -o yaml | kubectl apply -f -
  kubectl apply -n argocd -f https://raw.githubusercontent.com/argoproj/argo-cd/stable/manifests/install.yaml
  kubectl wait --for=condition=available --timeout=300s deployment/argocd-server -n argocd
  PASS=$(kubectl -n argocd get secret argocd-initial-admin-secret -o jsonpath="{.data.password}" | base64 -d)
  log "ArgoCD ready! Password: $PASS"
  warn "UI: kubectl port-forward svc/argocd-server -n argocd 8080:443"
}

step5() {
  log "STEP 5: K8s deploy"
  kubectl apply -f k8s/namespace/
  for S in "${SVCS[@]}"; do kubectl apply -f k8s/$S/deployment.yaml; done
  kubectl apply -f k8s/hpa/hpa.yaml
  kubectl apply -f k8s/ingress/ingress.yaml
  kubectl apply -f argocd/applications.yaml
  log "All deployed!"
}

step6() {
  log "STEP 6: Status"
  kubectl get pods     -n inventory-prod
  kubectl get services -n inventory-prod
  kubectl get hpa      -n inventory-prod
  kubectl get ingress  -n inventory-prod
}

echo "Options: 1=Full 2=Terraform 3=Docker+ECR 4=ArgoCD 5=K8s 6=Status"
read -p "Choose (1-6): " OPT
case $OPT in
  1) step1; step2; step3; step4; step5; step6 ;;
  2) step1 ;;
  3) step3 ;;
  4) step4 ;;
  5) step2; step5 ;;
  6) step6 ;;
  *) err "Invalid option" ;;
esac
log "Done! 🎉"
