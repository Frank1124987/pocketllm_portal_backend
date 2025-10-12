# Manual Deployment Steps (If Script Gets Stuck)

If the automated script gets stuck, follow these manual steps:

## Step 1: Set Your Project

```bash
# Replace with YOUR project ID
export PROJECT_ID="your-project-id"
export REGION="us-central1"
export SERVICE_NAME="pocketllm-backend"

# Verify it's correct
echo "Project ID: $PROJECT_ID"

# Set as active project
gcloud config set project $PROJECT_ID
```

## Step 2: Create Secret (One-Time)

```bash
cd backend

# Check if secret already exists
gcloud secrets describe firebase-credentials --project=$PROJECT_ID

# If it exists, update it:
gcloud secrets versions add firebase-credentials \
  --data-file=pocketllm-portal-firebase-adminsdk-fbsvc-9c68739fde.json \
  --project=$PROJECT_ID

# If it doesn't exist, create it:
gcloud secrets create firebase-credentials \
  --data-file=pocketllm-portal-firebase-adminsdk-fbsvc-9c68739fde.json \
  --replication-policy="automatic" \
  --project=$PROJECT_ID
```

**Expected output:**
```
Created secret [firebase-credentials].
```

## Step 3: Grant Permissions

```bash
# Get your project number
PROJECT_NUMBER=$(gcloud projects describe $PROJECT_ID --format="value(projectNumber)")
echo "Project number: $PROJECT_NUMBER"

# Grant access
gcloud secrets add-iam-policy-binding firebase-credentials \
  --member=serviceAccount:${PROJECT_NUMBER}-compute@developer.gserviceaccount.com \
  --role=roles/secretmanager.secretAccessor \
  --project=$PROJECT_ID
```

**Expected output:**
```
Updated IAM policy for secret [firebase-credentials].
```

## Step 4: Deploy to Cloud Run

```bash
# Make sure you're in the backend directory
cd backend

# Deploy (this takes 2-5 minutes)
gcloud run deploy $SERVICE_NAME \
  --source=. \
  --platform=managed \
  --region=$REGION \
  --allow-unauthenticated \
  --memory=2Gi \
  --cpu=2 \
  --timeout=300 \
  --max-instances=10 \
  --update-secrets=FIREBASE_CREDENTIALS=/run/secrets/firebase-credentials:latest \
  --project=$PROJECT_ID
```

**During deployment you'll see:**
```
Building using Buildpacks...
✓ Creating Container Repository
✓ Uploading sources
✓ Building Container
✓ Pushing Container
✓ Deploying Container
✓ Setting IAM Policy
Done.
Service [pocketllm-backend] revision [pocketllm-backend-00001] has been deployed.
```

## Step 5: Verify Deployment

```bash
# Get service URL
SERVICE_URL=$(gcloud run services describe $SERVICE_NAME \
  --region=$REGION \
  --project=$PROJECT_ID \
  --format="value(status.url)")

echo "Service URL: $SERVICE_URL"

# Test health endpoint
curl ${SERVICE_URL}/api/v1/health

# Should return:
# {"status":"healthy","timestamp":"..."}
```

## Step 6: Check Logs

```bash
# View recent logs
gcloud run logs read $SERVICE_NAME \
  --region=$REGION \
  --project=$PROJECT_ID \
  --limit=50

# Look for:
# ✓ Found Firebase credentials at secret mount: /run/secrets/firebase-credentials
# ✓ Firebase Admin SDK initialized successfully
```

## Step 7: Update Frontend

```bash
cd ../pocketllm_portal

# Create or update .env.local
echo "REACT_APP_API_URL=${SERVICE_URL}/api/v1" > .env.local

# Also add your Firebase config
cat >> .env.local <<EOF
REACT_APP_FIREBASE_API_KEY=your-key
REACT_APP_FIREBASE_AUTH_DOMAIN=your-domain
REACT_APP_FIREBASE_PROJECT_ID=your-project-id
REACT_APP_FIREBASE_STORAGE_BUCKET=your-bucket
REACT_APP_FIREBASE_MESSAGING_SENDER_ID=your-sender-id
REACT_APP_FIREBASE_APP_ID=your-app-id
EOF
```

## Step 8: Test Login

```bash
# Start frontend
npm start

# Open http://localhost:3000
# Click "Sign In with Google"
# Should work now!
```

---

## Troubleshooting Each Step

### Step 2: Secret Creation Fails

**Error:** `Permission denied`

**Fix:**
```bash
# Make sure you have permission
gcloud auth list

# Login if needed
gcloud auth login

# Or use application default credentials
gcloud auth application-default login
```

**Error:** `File not found`

**Fix:**
```bash
# Check file exists
ls -la pocketllm-portal-firebase-adminsdk-fbsvc-9c68739fde.json

# If not, download from Firebase Console
```

### Step 3: Permission Grant Fails

**Error:** `Project number not found`

**Fix:**
```bash
# Manually find project number
gcloud projects describe $PROJECT_ID

# Look for projectNumber in output
```

### Step 4: Deployment Gets Stuck

**What's happening:** Building container image (this is normal!)

**Progress indicators:**
- "Uploading sources" - 30 seconds
- "Building Container" - 2-3 minutes ⏳ (THIS IS THE SLOW PART)
- "Pushing Container" - 1 minute
- "Deploying Container" - 30 seconds

**If truly stuck (> 10 minutes):**
```bash
# Press Ctrl+C
# Try again with more verbose output
gcloud run deploy $SERVICE_NAME \
  --source=. \
  --region=$REGION \
  --project=$PROJECT_ID \
  --verbosity=debug
```

### Step 5: Health Check Fails

**Error:** `Could not resolve host`

**Wait:** Service might still be starting (wait 30 seconds)

**Fix:**
```bash
# Check service status
gcloud run services describe $SERVICE_NAME \
  --region=$REGION \
  --project=$PROJECT_ID
```

### Step 6: No Firebase Logs

**Problem:** Service account not mounted

**Fix:** Re-run step 4 making sure to include:
```bash
--update-secrets=FIREBASE_CREDENTIALS=/run/secrets/firebase-credentials:latest
```

---

## Common Stuck Points

### 1. "Building Container" Takes Forever

**Normal:** 2-5 minutes  
**Too long:** > 10 minutes

**If stuck > 10 minutes:**
```bash
# Cancel (Ctrl+C) and check build logs
gcloud builds list --project=$PROJECT_ID --limit=5

# Get specific build
gcloud builds log BUILD_ID --project=$PROJECT_ID
```

### 2. "Waiting for User Input"

The new script has `--quiet` flag to avoid this, but if prompted:
- For "Continue?" → Type `Y` and press Enter
- For "Region?" → Type `us-central1` and press Enter
- For "Allow unauthenticated?" → Type `Y` and press Enter

### 3. Network Timeout

**Error:** `Connection timeout`

**Fix:**
```bash
# Check internet connection
ping -c 3 google.com

# Check if behind proxy
echo $HTTP_PROXY
echo $HTTPS_PROXY

# If using VPN, try disconnecting
```

---

## Quick Verification Commands

After deployment, run these to verify everything:

```bash
# 1. Secret exists
gcloud secrets describe firebase-credentials --project=$PROJECT_ID

# 2. Secret has correct permissions
gcloud secrets get-iam-policy firebase-credentials --project=$PROJECT_ID

# 3. Service is deployed
gcloud run services list --project=$PROJECT_ID

# 4. Service has secret mounted
gcloud run services describe $SERVICE_NAME \
  --region=$REGION \
  --project=$PROJECT_ID \
  --format="yaml" | grep -A 5 secrets

# Should show:
#   secrets:
#   - mountPath: /run/secrets/firebase-credentials
#     name: FIREBASE_CREDENTIALS
```

---

## Summary

**Total time:** 5-10 minutes
- Step 1-3: 1 minute (setup)
- Step 4: 3-5 minutes (building & deploying)
- Step 5-8: 2 minutes (testing)

**Most common issue:** Step 4 takes time because it's building a Docker image. This is normal! Be patient.

**Success indicator:** 
```
✓ Found Firebase credentials at secret mount
✓ Firebase initialized successfully
```
in the logs.
