"""
Flask Application for Pathik AI Marketing Campaign Management
"""
import logging
from flask import Flask, request, jsonify
from flask_cors import CORS
from datetime import datetime
from models import db, Campaign
from config import Config
from google_ads_service import GoogleAdsService

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

app = Flask(__name__)
app.config.from_object(Config)
CORS(app)  # Enable CORS for React frontend

# Initialize database
db.init_app(app)

# Create tables
with app.app_context():
    db.create_all()
    logger.info("Database tables created")

@app.route('/api/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'message': 'Pathik AI API is running'}), 200

@app.route('/api/campaigns', methods=['POST'])
def create_campaign():
    """
    Create a new campaign (stored locally in PostgreSQL)
    
    Expected JSON body:
    {
        "name": "Campaign Name",
        "objective": "Sales|Leads|Website Traffic|Engagement",
        "campaign_type": "DEMAND_GEN|SEARCH|DISPLAY",
        "daily_budget": 100,
        "start_date": "2024-01-01",
        "end_date": "2024-12-31",
        "ad_group_name": "Ad Group Name",
        "ad_headline": "Ad Headline",
        "ad_description": "Ad Description",
        "asset_url": "https://example.com/image.jpg"
    }
    """
    try:
        data = request.get_json()
        
        # Validation
        required_fields = ['name', 'objective', 'daily_budget', 'start_date', 
                          'ad_group_name', 'ad_headline']
        for field in required_fields:
            if not data.get(field):
                return jsonify({'error': f'Missing required field: {field}'}), 400
        
        # Validate objective
        valid_objectives = ['Sales', 'Leads', 'Website Traffic', 'Engagement']
        if data.get('objective') not in valid_objectives:
            return jsonify({'error': f'Invalid objective. Must be one of: {", ".join(valid_objectives)}'}), 400
        
        # Validate daily_budget
        if not isinstance(data.get('daily_budget'), (int, float)) or data.get('daily_budget') <= 0:
            return jsonify({'error': 'daily_budget must be a positive number'}), 400
        
        # Parse dates
        try:
            start_date = datetime.strptime(data['start_date'], '%Y-%m-%d').date()
        except ValueError:
            return jsonify({'error': 'Invalid start_date format. Use YYYY-MM-DD'}), 400
        
        end_date = None
        if data.get('end_date'):
            try:
                end_date = datetime.strptime(data['end_date'], '%Y-%m-%d').date()
            except ValueError:
                return jsonify({'error': 'Invalid end_date format. Use YYYY-MM-DD'}), 400
        
        # Create campaign
        campaign = Campaign(
            name=data['name'],
            objective=data['objective'],
            campaign_type=data.get('campaign_type', 'DEMAND_GEN'),
            daily_budget=int(data['daily_budget']),
            start_date=start_date,
            end_date=end_date,
            status='DRAFT',
            ad_group_name=data['ad_group_name'],
            ad_headline=data['ad_headline'],
            ad_description=data.get('ad_description'),
            asset_url=data.get('asset_url')
        )
        
        db.session.add(campaign)
        db.session.commit()
        
        logger.info(f"Created campaign: {campaign.id} - {campaign.name}")
        return jsonify({'message': 'Campaign created successfully', 'campaign': campaign.to_dict()}), 201
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error creating campaign: {str(e)}")
        return jsonify({'error': f'Failed to create campaign: {str(e)}'}), 500

@app.route('/api/campaigns', methods=['GET'])
def get_campaigns():
    """Get all campaigns"""
    try:
        campaigns = Campaign.query.order_by(Campaign.created_at.desc()).all()
        return jsonify({
            'campaigns': [campaign.to_dict() for campaign in campaigns],
            'count': len(campaigns)
        }), 200
    except Exception as e:
        logger.error(f"Error fetching campaigns: {str(e)}")
        return jsonify({'error': f'Failed to fetch campaigns: {str(e)}'}), 500

@app.route('/api/campaigns/<campaign_id>', methods=['GET'])
def get_campaign(campaign_id):
    """Get a specific campaign by ID"""
    try:
        campaign = Campaign.query.get_or_404(campaign_id)
        return jsonify({'campaign': campaign.to_dict()}), 200
    except Exception as e:
        logger.error(f"Error fetching campaign {campaign_id}: {str(e)}")
        return jsonify({'error': f'Campaign not found: {str(e)}'}), 404

@app.route('/api/campaigns/<campaign_id>/publish', methods=['POST'])
def publish_campaign(campaign_id):
    """
    Publish a campaign to Google Ads
    
    Reads campaign from local DB, creates it in Google Ads,
    and updates the local record with Google Campaign ID
    """
    try:
        # Get campaign from database
        campaign = Campaign.query.get_or_404(campaign_id)
        
        if campaign.status == 'PUBLISHED':
            return jsonify({'error': 'Campaign is already published'}), 400
        
        # Check if Google Ads credentials are configured
        if not app.config.get('GOOGLE_ADS_DEVELOPER_TOKEN'):
            return jsonify({'error': 'Google Ads API credentials not configured'}), 500
        
        # Initialize Google Ads service
        google_ads_service = GoogleAdsService()
        
        # Prepare campaign data for Google Ads
        campaign_data = {
            'name': campaign.name,
            'objective': campaign.objective,
            'campaign_type': campaign.campaign_type,
            'daily_budget': campaign.daily_budget,
            'start_date': campaign.start_date,
            'end_date': campaign.end_date,
            'ad_group_name': campaign.ad_group_name,
            'ad_headline': campaign.ad_headline,
            'ad_description': campaign.ad_description,
            'asset_url': campaign.asset_url
        }
        
        # Create campaign in Google Ads
        google_campaign_id = google_ads_service.create_campaign(campaign_data)
        
        # Update local campaign record
        campaign.google_campaign_id = google_campaign_id
        campaign.status = 'PUBLISHED'
        db.session.commit()
        
        logger.info(f"Published campaign {campaign_id} to Google Ads with ID: {google_campaign_id}")
        return jsonify({
            'message': 'Campaign published successfully',
            'campaign': campaign.to_dict(),
            'google_campaign_id': google_campaign_id
        }), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error publishing campaign {campaign_id}: {str(e)}")
        return jsonify({'error': f'Failed to publish campaign: {str(e)}'}), 500

@app.route('/api/campaigns/<campaign_id>/pause', methods=['POST'])
def pause_campaign(campaign_id):
    """
    Pause/disable a campaign in Google Ads and update local status
    """
    try:
        campaign = Campaign.query.get_or_404(campaign_id)
        
        if campaign.status != 'PUBLISHED' or not campaign.google_campaign_id:
            return jsonify({'error': 'Campaign is not published or does not have a Google Campaign ID'}), 400
        
        # Check if Google Ads credentials are configured
        if not app.config.get('GOOGLE_ADS_DEVELOPER_TOKEN'):
            return jsonify({'error': 'Google Ads API credentials not configured'}), 500
        
        # Initialize Google Ads service
        google_ads_service = GoogleAdsService()
        
        # Pause campaign in Google Ads
        google_ads_service.pause_campaign(campaign.google_campaign_id)
        
        # Update local campaign status
        campaign.status = 'PAUSED'
        db.session.commit()
        
        logger.info(f"Paused campaign {campaign_id} in Google Ads")
        return jsonify({
            'message': 'Campaign paused successfully',
            'campaign': campaign.to_dict()
        }), 200
        
    except Exception as e:
        db.session.rollback()
        logger.error(f"Error pausing campaign {campaign_id}: {str(e)}")
        return jsonify({'error': f'Failed to pause campaign: {str(e)}'}), 500

@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Resource not found'}), 404

@app.errorhandler(500)
def internal_error(error):
    db.session.rollback()
    return jsonify({'error': 'Internal server error'}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)

