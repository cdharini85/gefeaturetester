# Implementation Plan: Transitioning to 3-Legged Interactive User OAuth Consent

This plan outlines the step-by-step process to configure the `gefeaturetester` agent to enforce **3-legged interactive user consent**. Under this setup, every user on Gemini Enterprise will be prompted with an explicit **"Authorize / Allow"** screen the first time they use the agent, shifting the trust boundary directly to the end-user.

---

## 🧠 Architectural Design & Platform Enforcement

Because the Gemini Enterprise platform natively supports **Authorization resources**, we can enforce 3-legged user consent **with zero modifications to your python agent application code**.

```mermaid
sequenceDiagram
    autonumber
    participant User as End User (dharinic@dharinic.altostrat.com)
    participant GE as Gemini Enterprise Web UI
    participant Gateway as Discovery Engine API Gateway
    participant Agent as Deployed Agent Engine Container
    
    User->>GE: Clicks on Agent / Sends Message
    GE->>Gateway: Verify user authorization token for "ge-dharinic-memories-auth"
    alt Token not present / Expired (First-time Use)
        Gateway-->>GE: Return 3-legged OAuth Consent screen
        GE-->>User: Prompt: "Authorize Feature Tester Agent to access your account?"
        User->>GE: Clicks "Allow" & authenticates
        GE->>Gateway: Save personal user OAuth token in credentials store
    end
    GE->>Agent: Forward message with active user OAuth token
    Agent-->>User: Respond with personalized profile/memories
```

---

## 🛠️ Detailed Steps

### Step 1: Configure OAuth Client ID in Google Cloud Console
We must register a secure OAuth client credentials pair in your GCP project:
1. Open your browser and go to the **APIs & Services → Credentials** page in your GCP project `data-science-464008`.
2. Click **Create credentials** and select **OAuth client ID**.
3. Set the **Application type** to **Web application**.
4. Add the following secure, Google-hosted Authorized Redirect URIs:
   - `https://vertexaisearch.cloud.google.com/oauth-redirect`
   - `https://vertexaisearch.cloud.google.com/static/oauth/oauth.html`
5. Click **Create** and record the generated **Client ID** and **Client Secret**.

---

### Step 2: Register the Authorization Resource with Gemini Enterprise
Using the active admin account `admin@dharinic.altostrat.com`, we create the authorization resource inside Gemini Enterprise (Discovery Engine) using a REST API call:

```bash
curl -X POST \
   -H "Authorization: Bearer $(gcloud auth print-access-token)" \
   -H "Content-Type: application/json" \
   -H "X-Goog-User-Project: data-science-464008" \
   "https://global-discoveryengine.googleapis.com/v1alpha/projects/410895463106/locations/global/authorizations?authorizationId=ge-dharinic-memories-auth" \
   -d '{
      "name": "projects/410895463106/locations/global/authorizations/ge-dharinic-memories-auth",
      "serverSideOauth2": {
         "clientId": "YOUR_OAUTH_CLIENT_ID",
         "clientSecret": "YOUR_OAUTH_CLIENT_SECRET",
         "authorizationUri": "https://accounts.google.com/o/oauth2/v2/auth?client_id=YOUR_OAUTH_CLIENT_ID&redirect_uri=https%3A%2F%2Fvertexaisearch.cloud.google.com%2Fstatic%2Foauth%2Foauth.html&scope=https%3A%2F%2Fwww.googleapis.com%2Fauth%2Fcloud-platform&include_granted_scopes=true&response_type=code&access_type=offline&prompt=consent",
         "tokenUri": "https://oauth2.googleapis.com/token"
      }
   }'
```
* *This registers the OAuth Client and maps the necessary Google Cloud Platform scope (`https://www.googleapis.com/auth/cloud-platform`) to a secure identifier: `ge-dharinic-memories-auth`.*

---

### Step 3: Publish the Agent with the Authorization ID
Since the Reasoning Engine (`1588946584496766976`) is already deployed and running perfectly in your project, we do **not** need to redeploy or rebuild the container! 

We only need to **re-register/publish** the agent to your Gemini Enterprise App catalog, explicitly providing the `--authorization-id` flag. This tells the platform to enforce the 3-legged consent flow:

```bash
agents-cli publish gemini-enterprise \
  --gemini-enterprise-app-id projects/410895463106/locations/global/collections/default_collection/engines/ge-dharinic_1779170429835 \
  --display-name "Gemini Enterprise Feature Tester" \
  --description "An agent that answers questions about Google Cloud features and Gemini Enterprise." \
  --authorization-id projects/410895463106/locations/global/authorizations/ge-dharinic-memories-auth
```

---

## ✅ Verification

Once published:
1. Have the test user `dharinic@dharinic.altostrat.com` open the Gemini Enterprise chat window.
2. Upon selecting the agent, the UI will immediately prompt them with:
   > *"Authorize Gemini Enterprise Feature Tester to access your account?"*
3. Once they click **Allow** and authenticate their account, they can chat with the agent normally.
4. All subsequent interactions will execute silently using their saved token.
