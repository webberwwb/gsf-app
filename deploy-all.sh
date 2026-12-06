#!/bin/bash
# Deploy all services to GCP Cloud Run
# Usage: ./deploy-all.sh [region] [service-account-key-path]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/set-gcloud-project.sh"

REGION=${1:-"us-central1"}
SERVICE_ACCOUNT_KEY="${2:-instance/service_accounts/focused-mote-477703-f0-0571d061607f.json}"

echo "Deploying to project: $PROJECT_ID, region: $REGION"

# Always authenticate with service account first (required for Cloud Build)
if [ -f "$SERVICE_ACCOUNT_KEY" ]; then
    echo "🔐 Authenticating with service account: $SERVICE_ACCOUNT_KEY"
    gcloud auth activate-service-account --key-file="$SERVICE_ACCOUNT_KEY" || {
        echo "Error: Failed to authenticate with service account"
        exit 1
    }
    echo "✅ Service account authenticated successfully"
    
    # Verify the active account
    ACTIVE_ACCOUNT=$(gcloud auth list --filter=status:ACTIVE --format="value(account)" | head -1)
    echo "📋 Active account: $ACTIVE_ACCOUNT"
else
    echo "Error: Service account key not found at $SERVICE_ACCOUNT_KEY"
    echo "Please ensure the service account key exists at: $SERVICE_ACCOUNT_KEY"
    exit 1
fi

# Set application default credentials to use the service account
export GOOGLE_APPLICATION_CREDENTIALS="$SERVICE_ACCOUNT_KEY"
echo "🔑 Set GOOGLE_APPLICATION_CREDENTIALS to service account key"

# Enable required APIs (skip if already enabled or if you don't have permission)
echo "Checking/enabling required APIs..."
gcloud services enable cloudbuild.googleapis.com run.googleapis.com containerregistry.googleapis.com --project=$PROJECT_ID 2>/dev/null || echo "APIs may already be enabled or require additional permissions. Continuing..."

# Function to update frontend version
# Function to extract version from sw.js
# Function to extract version from sw.js
get_frontend_version() {
    local APP_DIR=$1
    if [ -f "$APP_DIR/public/sw.js" ]; then
        grep "const VERSION = " "$APP_DIR/public/sw.js" | sed "s/.*const VERSION = '\([^']*\)'.*/\1/"
    else
        echo ""
    fi
}


update_frontend_version() {
    local APP_DIR=$1
    local VERSION=$(date +"%Y.%m.%d.%H%M")
    echo "🔄 Updating frontend version to: $VERSION"
    
    if [ -f "$APP_DIR/public/sw.js" ]; then
        sed -i '' "s/const VERSION = '[^']*'/const VERSION = '$VERSION'/" "$APP_DIR/public/sw.js"
        echo "✅ Service Worker version updated in $APP_DIR/public/sw.js"
        return 0
    else
        echo "⚠️  Warning: $APP_DIR/public/sw.js not found, skipping version update"
        return 1
    fi
}

# Function to wait for build to complete
wait_for_build() {
    local BUILD_ID=$1
    local PROJECT=$2
    echo "Waiting for build $BUILD_ID to complete..."
    while true; do
        STATUS=$(gcloud builds describe $BUILD_ID --project=$PROJECT --format="value(status)" 2>/dev/null || echo "UNKNOWN")
        case $STATUS in
            SUCCESS)
                echo "Build completed successfully!"
                return 0
                ;;
            FAILURE|CANCELLED|EXPIRED|TIMEOUT)
                echo "Build failed with status: $STATUS"
                return 1
                ;;
            QUEUED|WORKING|PENDING)
                echo "Build status: $STATUS. Waiting..."
                sleep 10
                ;;
            *)
                echo "Unknown build status: $STATUS. Waiting..."
                sleep 10
                ;;
        esac
    done
}

# Update frontend version first (before backend deployment so backend knows the version)
echo "🔄 Updating frontend version before deployment..."
cd app
update_frontend_version "$(pwd)"
FRONTEND_VERSION=$(get_frontend_version "$(pwd)")
echo "📦 Frontend version set to: $FRONTEND_VERSION"
cd ..

# Update admin version
echo "🔄 Updating admin version before deployment..."
cd admin
update_frontend_version "$(pwd)"
ADMIN_VERSION=$(get_frontend_version "$(pwd)")
echo "📦 Admin version set to: $ADMIN_VERSION"
cd ..

# Deploy Backend
echo "Building and deploying backend..."
cd backend
set +e
BUILD_OUTPUT=$(gcloud builds submit --async --tag gcr.io/$PROJECT_ID/gsf-app-backend --project=$PROJECT_ID 2>&1)
BUILD_EXIT=$?
set -e
echo "$BUILD_OUTPUT"
if [ $BUILD_EXIT -ne 0 ]; then
    echo "Error: Failed to submit build"
    exit $BUILD_EXIT
fi
# Extract build ID
BUILD_ID=$(echo "$BUILD_OUTPUT" | grep 'builds/' | sed -E 's/.*builds\/([a-f0-9-]+).*/\1/' | head -1)
if [ -z "$BUILD_ID" ]; then
    echo "Error: Could not extract build ID from output"
    exit 1
fi
wait_for_build $BUILD_ID $PROJECT_ID || {
    echo "Error: Backend build failed"
    exit 1
}

# Deploy the image produced by this build, rather than resolving a mutable tag.
BACKEND_IMAGE_DIGEST=$(gcloud builds describe "$BUILD_ID" --project="$PROJECT_ID" --format="value(results.images[0].digest)")
if [[ ! "$BACKEND_IMAGE_DIGEST" =~ ^sha256:[a-f0-9]{64}$ ]]; then
    echo "Error: Backend build did not return a valid image digest"
    exit 1
fi
BACKEND_IMAGE="gcr.io/$PROJECT_ID/gsf-app-backend@$BACKEND_IMAGE_DIGEST"
echo "Deploying backend image: $BACKEND_IMAGE"

ENV_VARS="MYSQL_DATABASE=gsf_app,GOOGLE_OAUTH_REDIRECT_URI=https://backend.grainstoryfarm.ca/api/auth/google/callback,ADMIN_FRONTEND_URL=https://admin.grainstoryfarm.ca,APP_FRONTEND_URL=https://app.grainstoryfarm.ca,APP_VERSION=$FRONTEND_VERSION,DEEPSEEK_MODEL=deepseek-flash,DEEPSEEK_BASE_URL=https://api.deepseek.com"
SECRETS="MYSQL_USER=mysql-user:latest,MYSQL_PASSWORD=mysql-password:latest,SECRET_KEY=secret-key:latest,TWILIO_ACCOUNT_SID=twilio-account-sid:latest,TWILIO_AUTH_TOKEN=twilio-auth-token:latest,GOOGLE_OAUTH_CLIENT_SECRET=google-oauth-client-secret:latest,CRON_SECRET=cron-secret:latest,STRIPE_SECRET_KEY=stripe-secret-key:latest,STRIPE_PUBLISHABLE_KEY=stripe-publishable-key:latest,STRIPE_WEBHOOK_SECRET=stripe-webhook-secret:latest,STRIPE_DASHBOARD_BASE=stripe-dashboard-base:latest,GOOGLE_MAPS_API_KEY=google-maps-api-key:latest,DEEPSEEK_API_KEY=deepseek-api-key:latest"

BACKEND_URL=$(gcloud run deploy gsf-app-backend \
    --image "$BACKEND_IMAGE" \
    --platform managed \
    --region $REGION \
    --allow-unauthenticated \
    --add-cloudsql-instances $PROJECT_ID:us-central1:gsf-app-mysql \
    --update-env-vars "$ENV_VARS" \
    --remove-env-vars MYSQL_USER,MYSQL_PASSWORD,SECRET_KEY,TWILIO_ACCOUNT_SID,TWILIO_AUTH_TOKEN,GOOGLE_OAUTH_CLIENT_SECRET,CRON_SECRET,STRIPE_SECRET_KEY,STRIPE_PUBLISHABLE_KEY,STRIPE_WEBHOOK_SECRET,STRIPE_DASHBOARD_BASE,GOOGLE_MAPS_API_KEY,DEEPSEEK_API_KEY \
    --update-secrets "$SECRETS" \
    --execution-environment gen2 \
    --session-affinity \
    --timeout 300 \
    --memory 512Mi \
    --cpu 1 \
    --max-instances 10 \
    --min-instances 1 \
    --no-cpu-throttling \
    --project=$PROJECT_ID \
    --format="value(status.url)")

# Cloud Run preserves traffic pinned to an older revision across deployments.
# Follow LATEST explicitly so a successful build also becomes the live backend.
bash "$SCRIPT_DIR/scripts/ensure-latest-traffic.sh" gsf-app-backend "$REGION" "$PROJECT_ID"

echo "Backend deployed at: $BACKEND_URL"

# Deploy Frontend
echo "Building and deploying frontend..."
cd ..

# Get Google Maps API key from Secret Manager for build-time use (required for Vite build)
echo "📋 Fetching Google Maps API key from Secret Manager..."
GOOGLE_MAPS_API_KEY=$(gcloud secrets versions access latest --secret="google-maps-api-key" --project=$PROJECT_ID 2>/dev/null || echo "")
if [ -z "$GOOGLE_MAPS_API_KEY" ]; then
    echo "❌ Error: Google Maps API key not found in Secret Manager"
    echo "   The secret 'google-maps-api-key' must exist in Secret Manager for the frontend build."
    exit 1
fi
echo "✅ Google Maps API key retrieved from Secret Manager"

# Build with substitutions for Vite env vars (needed at build time)
# Build from parent directory to include shared folder
BUILD_SUBSTITUTIONS="--substitutions=_VITE_API_BASE_URL=https://backend.grainstoryfarm.ca/api,_VITE_APP_PUBLIC_URL=https://app.grainstoryfarm.ca,_VITE_GOOGLE_MAPS_API_KEY=$GOOGLE_MAPS_API_KEY"

BUILD_OUTPUT=$(gcloud builds submit --async --config=app/cloudbuild.yaml $BUILD_SUBSTITUTIONS --project=$PROJECT_ID 2>&1)
BUILD_EXIT=$?
set -e
echo "$BUILD_OUTPUT"
if [ $BUILD_EXIT -ne 0 ]; then
    echo "Error: Failed to submit build"
    exit $BUILD_EXIT
fi
# Extract build ID
BUILD_ID=$(echo "$BUILD_OUTPUT" | grep 'builds/' | sed -E 's/.*builds\/([a-f0-9-]+).*/\1/' | head -1)
if [ -z "$BUILD_ID" ]; then
    echo "Error: Could not extract build ID from output"
    exit 1
fi
wait_for_build $BUILD_ID $PROJECT_ID || {
    echo "Error: Frontend build failed"
    exit 1
}
FRONTEND_URL=$(gcloud run deploy gsf-app-frontend \
    --image gcr.io/$PROJECT_ID/gsf-app-frontend:latest \
    --platform managed \
    --region $REGION \
    --allow-unauthenticated \
    --update-env-vars VITE_API_BASE_URL=https://backend.grainstoryfarm.ca/api \
    --project=$PROJECT_ID \
    --format="value(status.url)")

bash "$SCRIPT_DIR/scripts/ensure-latest-traffic.sh" gsf-app-frontend "$REGION" "$PROJECT_ID"
echo "Frontend deployed at: $FRONTEND_URL"

# Deploy Admin
echo "Building and deploying admin..."
# Already in gsf-app directory from frontend build
set +e
BUILD_OUTPUT=$(gcloud builds submit --async --config=admin/cloudbuild.yaml --substitutions=_VITE_API_BASE_URL=https://backend.grainstoryfarm.ca/api,_VITE_GOOGLE_MAPS_API_KEY=$GOOGLE_MAPS_API_KEY --project=$PROJECT_ID 2>&1)
BUILD_EXIT=$?
set -e
echo "$BUILD_OUTPUT"
if [ $BUILD_EXIT -ne 0 ]; then
    echo "Error: Failed to submit build"
    exit $BUILD_EXIT
fi
# Extract build ID
BUILD_ID=$(echo "$BUILD_OUTPUT" | grep 'builds/' | sed -E 's/.*builds\/([a-f0-9-]+).*/\1/' | head -1)
if [ -z "$BUILD_ID" ]; then
    echo "Error: Could not extract build ID from output"
    exit 1
fi
wait_for_build $BUILD_ID $PROJECT_ID || {
    echo "Error: Admin build failed"
    exit 1
}
ADMIN_URL=$(gcloud run deploy gsf-app-admin \
    --image gcr.io/$PROJECT_ID/gsf-app-admin \
    --platform managed \
    --region $REGION \
    --allow-unauthenticated \
    --update-env-vars VITE_API_BASE_URL=https://backend.grainstoryfarm.ca/api \
    --project=$PROJECT_ID \
    --format="value(status.url)")

bash "$SCRIPT_DIR/scripts/ensure-latest-traffic.sh" gsf-app-admin "$REGION" "$PROJECT_ID"
echo "Admin deployed at: $ADMIN_URL"

# Map custom domain to frontend
echo "Mapping custom domain app.grainstoryfarm.ca to frontend..."
gcloud beta run domain-mappings create \
    --service gsf-app-frontend \
    --domain app.grainstoryfarm.ca \
    --region $REGION \
    --project=$PROJECT_ID 2>/dev/null || {
    echo "Domain mapping may already exist. Checking status..."
    gcloud beta run domain-mappings describe app.grainstoryfarm.ca \
        --region $REGION \
        --project=$PROJECT_ID 2>/dev/null && echo "Domain mapping exists!" || echo "Note: Domain mapping creation may require additional permissions. Create it manually via Cloud Console if needed."
}

# Map custom domain to admin
echo "Mapping custom domain admin.grainstoryfarm.ca to admin..."
gcloud beta run domain-mappings create \
    --service gsf-app-admin \
    --domain admin.grainstoryfarm.ca \
    --region $REGION \
    --project=$PROJECT_ID 2>/dev/null || {
    echo "Domain mapping may already exist. Checking status..."
    gcloud beta run domain-mappings describe admin.grainstoryfarm.ca \
        --region $REGION \
        --project=$PROJECT_ID 2>/dev/null && echo "Domain mapping exists!" || echo "Note: Domain mapping creation may require additional permissions. Create it manually via Cloud Console if needed."
}

echo ""
echo "Deployment complete!"
echo "Backend URL: $BACKEND_URL"
echo "Frontend URL: $FRONTEND_URL"
echo "Admin URL: $ADMIN_URL"
echo "Custom domains:"
echo "  - app.grainstoryfarm.ca (may take a few minutes to propagate)"
echo "  - admin.grainstoryfarm.ca (may take a few minutes to propagate)"
