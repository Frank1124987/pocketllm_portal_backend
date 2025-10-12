#!/bin/bash
# Deploy backend to Cloud Run with Firebase credentials (Non-interactive version)

set -e  # Exit on error

# Configuration - UPDATE THESE!
PROJECT_ID="pocketllmportalbackend"  # ← CHANGE THIS TO YOUR PROJECT ID
REGION="us-west4"
SERVICE_NAME="pocketllmportalbackend"
SERVICE_ACCOUNT_FILE="pocketllm-portal-firebase-adminsdk-fbsvc-9c68739fde.json"

# Colors for output
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

echo "=========================================="
echo "Deploying Backend to Cloud Run"
echo "=========================================="
echo ""
echo "Project: $PROJECT_ID"
echo "Region: $REGION"
echo "Service: $SERVICE_NAME"
echo ""

# Validate configuration
if [ "$PROJECT_ID" == "your-project-id" ]; then
    echo -e "${RED}❌ Error: Please update PROJECT_ID in the script!${NC}"
    echo ""
    echo "Edit this script and change line 8:"
    echo '  PROJECT_ID="your-project-id"  ← Change this'
    echo ""
    echo "Find your project ID:"
    echo "  gcloud projects list"
    exit 1
fi

# Check if service account file exists
if [ ! -f "$SERVICE_ACCOUNT_FILE" ]; then
    echo -e "${RED}❌ Error: Firebase service account file not found!${NC}"
    echo "Expected: $SERVICE_ACCOUNT_FILE"
    echo ""
    echo "Download from Firebase Console:"
    echo "  1. Go to Firebase Console → Project Settings"
    echo "  2. Service Accounts tab"
    echo "  3. Click 'Generate new private key'"
    echo "  4. Save as: $SERVICE_ACCOUNT_FILE"
    exit 1
fi

echo -e "${GREEN}✓${NC} Found Firebase service account file"
echo ""

# Set active project
echo "Setting active project..."
gcloud config set project $PROJECT_ID
echo -e "${GREEN}✓${NC} Project set"
echo ""

# Using Secret Manager (most secure)
echo "=========================================="
echo "Using Secret Manager..."
echo "=========================================="
echo ""

# Check if secret exists
echo "Checking if secret exists..."
if gcloud secrets describe firebase-credentials --project=$PROJECT_ID &> /dev/null; then
    echo -e "${YELLOW}⚠️  Secret 'firebase-credentials' already exists${NC}"
    echo "Updating existing secret..."
    
    gcloud secrets versions add firebase-credentials \
        --data-file=$SERVICE_ACCOUNT_FILE \
        --project=$PROJECT_ID
    
    echo -e "${GREEN}✓${NC} Secret updated with new version"
else
    echo "Creating new secret..."
    
    gcloud secrets create firebase-credentials \
        --data-file=$SERVICE_ACCOUNT_FILE \
        --project=$PROJECT_ID \
        --replication-policy="automatic"
    
    echo -e "${GREEN}✓${NC} Secret created"
fi
echo ""

# Get project number
echo "Getting project number..."
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format="value(projectNumber)")
echo -e "${GREEN}✓${NC} Project number: $PROJECT_NUMBER"
echo ""

# Grant access to secret
echo "Granting Cloud Run access to secret..."
COMPUTE_SA="${PROJECT_NUMBER}-compute@developer.gserviceaccount.com"

gcloud secrets add-iam-policy-binding firebase-credentials \
    --member=serviceAccount:$COMPUTE_SA \
    --role=roles/secretmanager.secretAccessor \
    --project=$PROJECT_ID \
    --quiet \
    2>&1 | grep -v "Updated IAM policy" || true

echo -e "${GREEN}✓${NC} Access granted to: $COMPUTE_SA"
echo ""

# Check if Dockerfile exists
if [ ! -f "Dockerfile" ]; then
    echo -e "${YELLOW}⚠️  Dockerfile not found, will use automatic buildpacks${NC}"
fi
echo ""

# Build and deploy with secret
echo "=========================================="
echo "Building and deploying to Cloud Run..."
echo "=========================================="
echo "This will take 2-5 minutes..."
echo ""

gcloud run deploy $SERVICE_NAME \
    --source=. \
    --platform=managed \
    --region=$REGION \
    --allow-unauthenticated \
    --memory=2Gi \
    --cpu=2 \
    --timeout=300 \
    --max-instances=10 \
    --set-env-vars="OLLAMA_URL=https://ollama-deepseek-557655344075.us-west4.run.app" \
    --update-secrets=FIREBASE_CREDENTIALS=firebase-credentials:latest \
    --project=$PROJECT_ID \
    --quiet

echo ""
echo "=========================================="
echo -e "${GREEN}✓ Deployment complete!${NC}"
echo "=========================================="
echo ""

# Get service URL
echo "Getting service URL..."
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME \
    --region=$REGION \
    --project=$PROJECT_ID \
    --format="value(status.url)")

echo -e "${GREEN}Service URL:${NC} $SERVICE_URL"
echo ""

# Test health endpoint
echo "Testing health endpoint..."
echo "(Waiting 10 seconds for service to warm up...)"
sleep 10

if curl -s -f "${SERVICE_URL}/api/v1/health" > /dev/null 2>&1; then
    echo -e "${GREEN}✓${NC} Backend is healthy!"
else
    echo -e "${YELLOW}⚠️  Health check inconclusive (service might still be starting)${NC}"
fi
echo ""

# Show how to view logs
echo "=========================================="
echo "Next Steps"
echo "=========================================="
echo ""
echo "1. View logs:"
echo "   gcloud run logs tail $SERVICE_NAME --region=$REGION --project=$PROJECT_ID"
echo ""
echo "2. Update your frontend .env with:"
echo "   REACT_APP_API_URL=${SERVICE_URL}/api/v1"
echo ""
echo "3. Test login from your frontend!"
echo ""
echo "4. If issues, check logs for:"
echo "   - '✓ Firebase initialized successfully'"
echo "   - '✓ Token verified successfully'"
echo ""

# Optional: Open logs in browser
read -t 5 -p "Open logs in browser? (y/n - auto-skip in 5s): " -n 1 -r
echo ""
if [[ $REPLY =~ ^[Yy]$ ]]; then
    echo "Opening logs..."
    gcloud run services logs read $SERVICE_NAME --region=$REGION --project=$PROJECT_ID --limit=50
fi

echo ""
echo -e "${GREEN}Done! 🚀${NC}"
