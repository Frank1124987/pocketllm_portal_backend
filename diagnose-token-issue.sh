#!/bin/bash
# Quick diagnostic script for "Invalid Token" issues

echo "=========================================="
echo "Firebase Token Issue Diagnostic"
echo "=========================================="
echo ""

# Check if in backend directory
if [ ! -f "requirements.txt" ]; then
    echo "❌ Run this from the backend/ directory"
    exit 1
fi

# 1. Check service account file
echo "1. Checking Firebase service account file..."
if [ -f "pocketllm-portal-firebase-adminsdk-fbsvc-9c68739fde.json" ]; then
    echo "   ✓ Service account file exists"
    PROJECT_ID=$(cat pocketllm-portal-firebase-adminsdk-fbsvc-9c68739fde.json | grep -o '"project_id": "[^"]*"' | cut -d'"' -f4)
    echo "   Project ID: $PROJECT_ID"
else
    echo "   ❌ Service account file NOT found"
    echo "   Download from: Firebase Console → Project Settings → Service Accounts"
fi
echo ""

# 2. Check if deployed to Cloud Run
echo "2. Checking Cloud Run deployment..."
read -p "   Enter your Cloud Run service name (default: pocketllm-backend): " SERVICE_NAME
SERVICE_NAME=${SERVICE_NAME:-pocketllm-backend}

read -p "   Enter your region (default: us-central1): " REGION
REGION=${REGION:-us-central1}

if gcloud run services describe $SERVICE_NAME --region=$REGION &> /dev/null; then
    echo "   ✓ Service exists: $SERVICE_NAME"
    
    # Check if secret is mounted
    echo ""
    echo "3. Checking if Firebase secret is mounted..."
    SECRET_CHECK=$(gcloud run services describe $SERVICE_NAME --region=$REGION --format="yaml" | grep -A 3 "secrets:" | grep "firebase-credentials")
    
    if [ -n "$SECRET_CHECK" ]; then
        echo "   ✓ Firebase credentials secret is mounted"
    else
        echo "   ❌ Firebase credentials secret is NOT mounted"
        echo "   This is likely your problem!"
        echo ""
        echo "   Fix:"
        echo "   ./deploy-cloud-run-with-firebase.sh"
    fi
else
    echo "   ❌ Service not found: $SERVICE_NAME"
    echo "   Deploy first with: ./deploy-cloud-run-with-firebase.sh"
fi
echo ""

# 4. Check logs
echo "4. Checking recent logs for Firebase initialization..."
echo "   (This may take a moment...)"
echo ""

LOGS=$(gcloud run logs read $SERVICE_NAME --region=$REGION --limit=100 2>&1 | grep -i firebase)

if [ -n "$LOGS" ]; then
    echo "$LOGS"
else
    echo "   No Firebase-related logs found"
    echo "   Try: gcloud run logs tail $SERVICE_NAME --region=$REGION"
fi
echo ""

# 5. Get service URL
echo "5. Service information..."
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME --region=$REGION --format="value(status.url)" 2>&1)
if [ $? -eq 0 ]; then
    echo "   URL: $SERVICE_URL"
    echo ""
    echo "   Update your frontend .env:"
    echo "   REACT_APP_API_URL=${SERVICE_URL}/api/v1"
else
    echo "   Could not get service URL"
fi
echo ""

# 6. Summary
echo "=========================================="
echo "Summary"
echo "=========================================="
echo ""
echo "Common fixes:"
echo "  1. Mount Firebase secret:"
echo "     ./deploy-cloud-run-with-firebase.sh"
echo ""
echo "  2. Test token locally:"
echo "     python test_firebase_token.py YOUR_TOKEN"
echo ""
echo "  3. Check frontend uses same Firebase project"
echo ""
echo "  4. View live logs:"
echo "     gcloud run logs tail $SERVICE_NAME --region=$REGION"
echo ""
