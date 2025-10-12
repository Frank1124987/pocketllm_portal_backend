# Cloud Run Secret Syntax Reference

## ❌ Wrong Syntax (Old/Incorrect)

```bash
# This will give error: "not a valid secret name"
--update-secrets=FIREBASE_CREDENTIALS=/run/secrets/firebase-credentials:latest
```

## ✅ Correct Syntax (New)

```bash
# Correct format
--update-secrets=FIREBASE_CREDENTIALS=firebase-credentials:latest
```

---

## Format Breakdown

```bash
--update-secrets=ENV_VAR_NAME=SECRET_NAME:VERSION
```

Where:
- **ENV_VAR_NAME**: Environment variable to set in container (`FIREBASE_CREDENTIALS`)
- **SECRET_NAME**: Name of secret in Secret Manager (`firebase-credentials`)
- **VERSION**: Version of secret (`latest`, or `1`, `2`, `3`, etc.)

---

## How It Works

### What You Specify:
```bash
--update-secrets=FIREBASE_CREDENTIALS=firebase-credentials:latest
```

### What Cloud Run Does:
1. Reads secret `firebase-credentials` from Secret Manager
2. Mounts it to `/run/secrets/firebase-credentials` in the container
3. Sets environment variable `FIREBASE_CREDENTIALS` to `/run/secrets/firebase-credentials`

### What Your Code Does:
```python
# In firebase_service.py
secret_path = '/run/secrets/firebase-credentials'
if os.path.exists(secret_path):
    cred = credentials.Certificate(secret_path)
```

---

## Complete Working Command

```bash
gcloud run deploy pocketllm-backend \
  --source=. \
  --region=us-central1 \
  --allow-unauthenticated \
  --memory=2Gi \
  --cpu=2 \
  --timeout=300 \
  --max-instances=10 \
  --update-secrets=FIREBASE_CREDENTIALS=firebase-credentials:latest \
  --project=your-project-id
```

---

## Multiple Secrets Example

If you need multiple secrets:

```bash
--update-secrets=FIREBASE_CREDENTIALS=firebase-credentials:latest,API_KEY=my-api-key:latest
```

Or on separate lines:

```bash
gcloud run deploy pocketllm-backend \
  --source=. \
  --update-secrets=FIREBASE_CREDENTIALS=firebase-credentials:latest \
  --update-secrets=API_KEY=my-api-key:latest \
  --region=us-central1
```

---

## Verify Secret is Mounted

After deployment:

```bash
# Check service configuration
gcloud run services describe pocketllm-backend \
  --region=us-central1 \
  --format="yaml" | grep -A 10 secrets

# Should show:
# secrets:
# - name: FIREBASE_CREDENTIALS
#   secret: firebase-credentials
#   version: latest
```

---

## Check Logs

```bash
gcloud run logs read pocketllm-backend --region=us-central1 --limit=50

# Look for:
# ✓ Found Firebase credentials at secret mount: /run/secrets/firebase-credentials
# ✓ Firebase Admin SDK initialized successfully
```

---

## Common Mistakes

### ❌ Mistake 1: Including the mount path
```bash
--update-secrets=VAR=/run/secrets/firebase-credentials:latest
# Error: '/run/secrets/firebase-credentials' is not a valid secret name
```

### ❌ Mistake 2: Wrong secret name
```bash
--update-secrets=FIREBASE_CREDENTIALS=firebase-creds:latest
# Error: Secret 'firebase-creds' not found (if typo)
```

### ❌ Mistake 3: Forgetting the version
```bash
--update-secrets=FIREBASE_CREDENTIALS=firebase-credentials
# May work but recommended to specify :latest or version number
```

### ✅ Correct
```bash
--update-secrets=FIREBASE_CREDENTIALS=firebase-credentials:latest
```

---

## Quick Fix Commands

If you already deployed with wrong syntax, just redeploy with correct syntax:

```bash
# Update the service
gcloud run services update pocketllm-backend \
  --update-secrets=FIREBASE_CREDENTIALS=firebase-credentials:latest \
  --region=us-central1

# No need to rebuild, just updates the configuration
```

---

## Summary

**Old format (doesn't work):**
```
ENV_VAR=/full/path/to/secret:version
```

**New format (works):**
```
ENV_VAR=secret-name:version
```

Cloud Run automatically handles the mounting path for you!
