from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

# Import all models to register them
from models.user import User, AuthToken, UserRole
from models.otp_attempt import OTPAttempt
from models.address import Address
from models.product_category import ProductCategory
from models.product import Product
from models.product_variant import ProductVariant
from models.groupdeal import GroupDeal, GroupDealProduct
from models.order import Order, OrderItem
from models.order_audit import OrderAuditEvent
from models.agent import AgentThread, AgentMessage, AgentAction
from models.supplier import Supplier
from models.product_sales_stats import ProductSalesStats
from models.delivery_fee_config import DeliveryFeeConfig
from models.sdr import SDR, CommissionRule, CommissionRecord, CommissionExcludedUser, QuarterlyBonus
from models.customer_feedback import CustomerFeedback, FeedbackContext, FeedbackOutcome
from models.work_document import WorkDocument, ActionItem
from models.credit_transaction import CreditTransaction
from models.referral_program import ReferralProgramConfig, ReferralRecord
from models.fulfillment import FulfillmentProfile, FulfillmentWorkSession, FulfillmentPayout, FulfillmentSettlement
from models.recipe import Recipe, RecipeProduct, RecipeHeart, RecipeCollect, RecipeComment
from models.b_merchant import BMerchant, BDelivery, BDeliveryLine
from models.influencer import (
    InfluencerProfile,
    InfluencerProgramConfig,
    InfluencerProductRate,
    InfluencerRateOverride,
    InfluencerCommissionEntry,
)

