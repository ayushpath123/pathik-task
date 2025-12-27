# Pathik AI - Marketing Campaign Manager

A full-stack application for creating and managing Google Ads campaigns. Built with React, Flask, PostgreSQL, and Google Ads API.

## Features

- ✅ Create marketing campaigns and store them locally in PostgreSQL
- ✅ Publish campaigns to Google Ads (creates as PAUSED/INACTIVE by default)
- ✅ View all campaigns with their status
- ✅ Pause published campaigns
- ✅ Support for Demand Gen campaigns (Discovery campaigns)
- ✅ Multiple campaign objectives (Sales, Leads, Website Traffic, Engagement)

## Tech Stack

### Backend
- **Python 3.x**
- **Flask** - Web framework
- **SQLAlchemy** - ORM for database operations
- **PostgreSQL** - Database (via Docker)
- **Google Ads API** - Official Google Ads client library

### Frontend
- **React** - UI framework
- **Axios** - HTTP client for API calls

### Infrastructure
- **Docker & Docker Compose** - PostgreSQL container

## Project Structure

```
Assignments/
├── backend/
│   ├── app.py                 # Flask application and API endpoints
│   ├── models.py              # SQLAlchemy models
│   ├── config.py              # Configuration management
│   ├── google_ads_service.py  # Google Ads API integration
│   └── requirements.txt       # Python dependencies
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── CampaignForm.js    # Campaign creation form
│   │   │   ├── CampaignForm.css
│   │   │   ├── CampaignList.js    # Campaign listing component
│   │   │   └── CampaignList.css
│   │   ├── services/
│   │   │   └── api.js             # API service layer
│   │   ├── App.js
│   │   └── App.css
│   └── package.json
├── docker-compose.yml         # PostgreSQL Docker configuration
└── README.md
```

## Prerequisites

1. **Python 3.8+** installed
2. **Node.js 14+** and npm installed
3. **Docker** and **Docker Compose** installed
4. **Google Ads API Credentials**:
   - Developer Token
   - OAuth 2.0 Client ID and Client Secret
   - Refresh Token
   - Login Customer ID (if using MCC)
   - Customer Account ID

## Setup Instructions

### 1. Clone and Navigate to Project

```bash
cd /home/ayush/Downloads/Assignments
```

### 2. Start PostgreSQL Database

```bash
docker-compose up -d
```

This will start a PostgreSQL container on port 5432 with:
- Database: `pathik_ai_db`
- User: `pathik_user`
- Password: `pathik_password`

Verify the database is running:
```bash
docker ps
```

### 3. Backend Setup

```bash
cd backend

# Create virtual environment (recommended)
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

#### Configure Environment Variables

Create a `.env` file in the `backend/` directory:

```bash
cp .env.example .env  # If .env.example exists, or create manually
```

Edit `.env` with your credentials:

```env
# Database Configuration
DATABASE_URL=postgresql://pathik_user:pathik_password@localhost:5432/pathik_ai_db

# Google Ads API Configuration
GOOGLE_ADS_DEVELOPER_TOKEN=your_developer_token_here
GOOGLE_ADS_CLIENT_ID=your_client_id_here
GOOGLE_ADS_CLIENT_SECRET=your_client_secret_here
GOOGLE_ADS_REFRESH_TOKEN=your_refresh_token_here
GOOGLE_ADS_LOGIN_CUSTOMER_ID=your_login_customer_id_here  # Optional, for MCC accounts
GOOGLE_ADS_CUSTOMER_ID=your_customer_id_here

# Flask Configuration
FLASK_ENV=development
FLASK_DEBUG=True
SECRET_KEY=your-secret-key-here-change-in-production
```

#### Run Backend

```bash
python app.py
```

The backend will run on `http://localhost:5000`

### 4. Frontend Setup

Open a new terminal:

```bash
cd frontend

# Install dependencies
npm install

# Create .env file (optional, defaults to localhost:5000)
echo "REACT_APP_API_URL=http://localhost:5000/api" > .env

# Start development server
npm start
```

The frontend will run on `http://localhost:3000`

## Google Ads API Setup

### Step 1: Get Developer Token

1. Go to [Google Ads API Center](https://ads.google.com/aw/apicenter)
2. Apply for a developer token (may take 1-2 business days for approval)
3. Once approved, copy your developer token

### Step 2: Create OAuth 2.0 Credentials

1. Go to [Google Cloud Console](https://console.cloud.google.com/)
2. Create a new project or select an existing one
3. Enable the **Google Ads API**
4. Go to **APIs & Services** > **Credentials**
5. Create **OAuth 2.0 Client ID** credentials:
   - Application type: **Web application**
   - Authorized redirect URIs: `http://localhost:8080` (or your callback URL)

### Step 3: Get Refresh Token

You can use the [Google OAuth 2.0 Playground](https://developers.google.com/oauthplayground/) or a script:

1. Use the OAuth 2.0 Playground:
   - Select "Google Ads API" scope
   - Authorize and get the refresh token

2. Or use the official Google Ads API authentication script:
   ```bash
   python -m pip install google-ads
   python -m google.ads.googleads.examples.authentication.authenticate_in_desktop_application
   ```

### Step 4: Get Customer IDs

- **Customer ID**: Your Google Ads account ID (format: `123-456-7890`)
- **Login Customer ID**: Your MCC (Manager) account ID (if applicable, format: `123-456-7890`)

You can find these in your Google Ads account settings.

## API Documentation

### Base URL
```
http://localhost:5000/api
```

### Endpoints

#### 1. Health Check
```
GET /api/health
```
Returns API health status.

**Response:**
```json
{
  "status": "healthy",
  "message": "Pathik AI API is running"
}
```

#### 2. Create Campaign
```
POST /api/campaigns
```
Creates a new campaign in the local database (status: DRAFT).

**Request Body:**
```json
{
  "name": "Summer Sale Campaign",
  "objective": "Website Traffic",
  "campaign_type": "DEMAND_GEN",
  "daily_budget": 50,
  "start_date": "2024-06-01",
  "end_date": "2024-08-31",
  "ad_group_name": "Summer Sale Ad Group",
  "ad_headline": "Summer Sale - Up to 50% Off",
  "ad_description": "Shop now and save big on summer items",
  "asset_url": "https://example.com/image.jpg"
}
```

**Response:**
```json
{
  "message": "Campaign created successfully",
  "campaign": {
    "id": "uuid",
    "name": "Summer Sale Campaign",
    "status": "DRAFT",
    ...
  }
}
```

#### 3. Get All Campaigns
```
GET /api/campaigns
```

**Response:**
```json
{
  "campaigns": [...],
  "count": 5
}
```

#### 4. Get Single Campaign
```
GET /api/campaigns/<campaign_id>
```

#### 5. Publish Campaign to Google Ads
```
POST /api/campaigns/<campaign_id>/publish
```
Publishes a DRAFT campaign to Google Ads. Creates the campaign as **PAUSED** by default.

**Response:**
```json
{
  "message": "Campaign published successfully",
  "campaign": {...},
  "google_campaign_id": "1234567890"
}
```

#### 6. Pause Campaign
```
POST /api/campaigns/<campaign_id>/pause
```
Pauses a published campaign in Google Ads and updates local status.

## Database Schema

### Campaigns Table

| Field | Type | Description |
|-------|------|-------------|
| id | UUID | Primary key |
| name | String | Campaign name |
| objective | String | Sales, Leads, Website Traffic, Engagement |
| campaign_type | String | DEMAND_GEN, SEARCH, DISPLAY |
| daily_budget | Integer | Daily budget amount |
| start_date | Date | Campaign start date |
| end_date | Date | Campaign end date (optional) |
| status | String | DRAFT, PUBLISHED, PAUSED |
| google_campaign_id | String | Google Ads campaign ID |
| ad_group_name | String | Ad group name |
| ad_headline | String | Ad headline |
| ad_description | Text | Ad description |
| asset_url | String | Asset/image URL |
| created_at | Timestamp | Creation timestamp |
| updated_at | Timestamp | Last update timestamp |

## Design Notes

### Backend Architecture

1. **Separation of Concerns**:
   - `app.py`: API routes and request handling
   - `models.py`: Database models
   - `google_ads_service.py`: Google Ads API integration
   - `config.py`: Configuration management

2. **Error Handling**:
   - Comprehensive try-catch blocks
   - Proper HTTP status codes
   - Detailed error messages for debugging

3. **Database**:
   - SQLAlchemy ORM for type safety and migrations
   - UUID primary keys for better scalability
   - Timestamps for audit trails

4. **Google Ads Integration**:
   - Service class pattern for reusability
   - Campaigns created as PAUSED to prevent charges
   - Support for Discovery (Demand Gen) campaigns
   - Proper error handling for API failures

### Frontend Architecture

1. **Component Structure**:
   - `CampaignForm`: Handles campaign creation
   - `CampaignList`: Displays all campaigns
   - `api.js`: Centralized API service layer

2. **State Management**:
   - React hooks for local state
   - Refresh trigger pattern for list updates

3. **User Experience**:
   - Form validation
   - Loading states
   - Error and success messages
   - Responsive design

## Troubleshooting

### Database Connection Issues

```bash
# Check if PostgreSQL container is running
docker ps

# Check logs
docker-compose logs postgres

# Restart container
docker-compose restart postgres
```

### Google Ads API Errors

1. **Invalid Credentials**: Verify all environment variables are set correctly
2. **Developer Token Not Approved**: Wait for approval or use test account
3. **Customer ID Format**: Ensure format is `123-456-7890` (with dashes)
4. **Campaign Creation Fails**: Check Google Ads account permissions and budget limits

### CORS Issues

If you see CORS errors, ensure Flask-CORS is installed and `CORS(app)` is called in `app.py`.

## Testing

### Manual Testing

1. Create a campaign via the form
2. Verify it appears in the campaign list with status "DRAFT"
3. Click "Publish" and verify Google Campaign ID is assigned
4. Check Google Ads account to see the paused campaign
5. Click "Pause" to disable the campaign

### Database Verification

```bash
# Connect to PostgreSQL
docker exec -it pathik_ai_postgres psql -U pathik_user -d pathik_ai_db

# Query campaigns
SELECT id, name, status, google_campaign_id FROM campaigns;
```

## Future Enhancements

- [ ] Unit tests for backend and frontend
- [ ] Docker Compose for full stack (backend + frontend + DB)
- [ ] Form validation library (Yup, Formik)
- [ ] Advanced state management (Redux/Zustand)
- [ ] Campaign editing functionality
- [ ] Campaign performance metrics
- [ ] Asset upload functionality
- [ ] Multiple ad variations per campaign

## License

This project is created for assignment purposes.

## Support

For issues or questions, please check:
- [Google Ads API Documentation](https://developers.google.com/google-ads/api/docs/start)
- [Flask Documentation](https://flask.palletsprojects.com/)
- [React Documentation](https://react.dev/)

