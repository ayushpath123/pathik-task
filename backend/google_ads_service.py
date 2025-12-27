"""
Google Ads API Service
Handles campaign creation and management via Google Ads API
"""
import logging
from google.ads.googleads.client import GoogleAdsClient
from google.ads.googleads.errors import GoogleAdsException
from flask import current_app

logger = logging.getLogger(__name__)

class GoogleAdsService:
    """Service for interacting with Google Ads API"""
    
    def __init__(self):
        """Initialize Google Ads client"""
        try:
            # Load credentials from environment variables
            credentials = {
                "developer_token": current_app.config['GOOGLE_ADS_DEVELOPER_TOKEN'],
                "client_id": current_app.config['GOOGLE_ADS_CLIENT_ID'],
                "client_secret": current_app.config['GOOGLE_ADS_CLIENT_SECRET'],
                "refresh_token": current_app.config['GOOGLE_ADS_REFRESH_TOKEN'],
            }
            
            # Add login_customer_id only if provided
            login_customer_id = current_app.config.get('GOOGLE_ADS_LOGIN_CUSTOMER_ID')
            if login_customer_id:
                credentials["login_customer_id"] = login_customer_id
            
            # Create client with credentials
            self.client = GoogleAdsClient.load_from_dict(credentials)
            self.customer_id = current_app.config['GOOGLE_ADS_CUSTOMER_ID']
        except Exception as e:
            logger.error(f"Failed to initialize Google Ads client: {str(e)}")
            raise
    
    def create_campaign(self, campaign_data):
        """
        Create a campaign in Google Ads
        
        Args:
            campaign_data: Dictionary containing campaign details
            
        Returns:
            str: Google Ads campaign ID
        """
        try:
            customer_id = self.customer_id
            campaign_service = self.client.get_service("CampaignService")
            campaign_budget_service = self.client.get_service("CampaignBudgetService")
            ad_group_service = self.client.get_service("AdGroupService")
            ad_group_ad_service = self.client.get_service("AdGroupAdService")
            
            # Create campaign budget
            budget_operation = self.client.get_type("CampaignBudgetOperation")
            budget = budget_operation.create
            budget.name = f"{campaign_data['name']} Budget"
            budget.delivery_method = self.client.enums.BudgetDeliveryMethodEnum.STANDARD
            budget.amount_micros = campaign_data['daily_budget'] * 1_000_000  # Convert to micros
            
            budget_response = campaign_budget_service.mutate_campaign_budgets(
                customer_id=customer_id, operations=[budget_operation]
            )
            budget_resource_name = budget_response.results[0].resource_name
            
            # Create campaign
            campaign_operation = self.client.get_type("CampaignOperation")
            campaign = campaign_operation.create
            campaign.name = campaign_data['name']
            campaign.advertising_channel_type = self.client.enums.AdvertisingChannelTypeEnum.DISCOVERY
            campaign.status = self.client.enums.CampaignStatusEnum.PAUSED  # Create as PAUSED/INACTIVE
            campaign.campaign_budget = budget_resource_name
            campaign.start_date = campaign_data['start_date'].strftime("%Y-%m-%d")
            
            if campaign_data.get('end_date'):
                campaign.end_date = campaign_data['end_date'].strftime("%Y-%m-%d")
            
            # Set campaign objective (bidding strategy)
            if campaign_data['objective'] == 'Leads':
                campaign.bidding_strategy_type = self.client.enums.BiddingStrategyTypeEnum.TARGET_CPA
            elif campaign_data['objective'] == 'Website Traffic':
                campaign.bidding_strategy_type = self.client.enums.BiddingStrategyTypeEnum.MAXIMIZE_CLICKS
            else:
                # Default bidding strategy
                campaign.bidding_strategy_type = self.client.enums.BiddingStrategyTypeEnum.MAXIMIZE_CONVERSIONS
            
            campaign_response = campaign_service.mutate_campaigns(
                customer_id=customer_id, operations=[campaign_operation]
            )
            campaign_resource_name = campaign_response.results[0].resource_name
            google_campaign_id = campaign_resource_name.split("/")[-1]
            
            # Create ad group
            ad_group_operation = self.client.get_type("AdGroupOperation")
            ad_group = ad_group_operation.create
            ad_group.name = campaign_data['ad_group_name']
            ad_group.campaign = campaign_resource_name
            ad_group.status = self.client.enums.AdGroupStatusEnum.ENABLED
            
            ad_group_response = ad_group_service.mutate_ad_groups(
                customer_id=customer_id, operations=[ad_group_operation]
            )
            ad_group_resource_name = ad_group_response.results[0].resource_name
            
            # Create ad (Discovery/Responsive Display Ad)
            ad_operation = self.client.get_type("AdGroupAdOperation")
            ad_group_ad = ad_operation.create
            ad_group_ad.ad_group = ad_group_resource_name
            ad_group_ad.status = self.client.enums.AdGroupAdStatusEnum.ENABLED
            
            # Create responsive display ad
            ad = ad_group_ad.ad
            ad.type_ = self.client.enums.AdTypeEnum.RESPONSIVE_DISPLAY_AD
            
            # Set headlines
            ad.responsive_display_ad.headlines.add().text = campaign_data['ad_headline']
            if len(campaign_data.get('ad_headline', '')) > 30:
                # Add second headline if first is long enough
                ad.responsive_display_ad.headlines.add().text = campaign_data['ad_headline'][:30]
            
            # Set descriptions
            if campaign_data.get('ad_description'):
                ad.responsive_display_ad.descriptions.add().text = campaign_data['ad_description']
            
            # Note: Asset URLs need to be uploaded as assets first in Google Ads
            # For now, we'll skip direct URL assignment as it requires asset creation
            # This can be enhanced later to upload and link assets properly
            
            ad_group_ad_response = ad_group_ad_service.mutate_ad_group_ads(
                customer_id=customer_id, operations=[ad_operation]
            )
            
            logger.info(f"Successfully created campaign {google_campaign_id} in Google Ads")
            return google_campaign_id
            
        except GoogleAdsException as ex:
            error_messages = []
            for error in ex.failure.errors:
                error_messages.append(f"Error with message: {error.message}")
                if error.location:
                    for field_path_element in error.location.field_path_elements:
                        error_messages.append(f"\tOn field: {field_path_element.field_name}")
            error_str = "\n".join(error_messages)
            logger.error(f"Google Ads API error: {error_str}")
            raise Exception(f"Google Ads API error: {error_str}")
        except Exception as e:
            logger.error(f"Failed to create campaign in Google Ads: {str(e)}")
            raise
    
    def pause_campaign(self, google_campaign_id):
        """
        Pause/disable a campaign in Google Ads
        
        Args:
            google_campaign_id: Google Ads campaign ID
            
        Returns:
            bool: True if successful
        """
        try:
            customer_id = self.customer_id
            campaign_service = self.client.get_service("CampaignService")
            
            # Build the resource name
            campaign_resource_name = campaign_service.campaign_path(customer_id, google_campaign_id)
            
            # Create update operation
            campaign_operation = self.client.get_type("CampaignOperation")
            campaign = campaign_operation.update
            campaign.resource_name = campaign_resource_name
            campaign.status = self.client.enums.CampaignStatusEnum.PAUSED
            
            # Set update mask - only update status field
            update_mask = self.client.get_type("FieldMask")()
            update_mask.paths.append("status")
            campaign_operation.update_mask.CopyFrom(update_mask)
            
            # Execute the update
            campaign_service.mutate_campaigns(
                customer_id=customer_id, operations=[campaign_operation]
            )
            
            logger.info(f"Successfully paused campaign {google_campaign_id} in Google Ads")
            return True
            
        except GoogleAdsException as ex:
            error_messages = []
            for error in ex.failure.errors:
                error_messages.append(f"Error with message: {error.message}")
            error_str = "\n".join(error_messages)
            logger.error(f"Google Ads API error: {error_str}")
            raise Exception(f"Google Ads API error: {error_str}")
        except Exception as e:
            logger.error(f"Failed to pause campaign in Google Ads: {str(e)}")
            raise

