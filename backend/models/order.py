from models.base import BaseModel, utc_now
from models import db
from sqlalchemy import JSON, Numeric, and_
from sqlalchemy.orm import backref, foreign
from datetime import datetime
from constants.status_enums import OrderStatus, PaymentStatus, DeliveryMethod, DeliveryHandler

class Order(BaseModel):
    """Order model - tracks order details, payment, pickup status, and points"""
    __tablename__ = 'orders'
    
    user_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=False, index=True)
    group_deal_id = db.Column(db.Integer, db.ForeignKey('group_deals.id'), nullable=False, index=True)
    address_id = db.Column(db.Integer, db.ForeignKey('addresses.id'), nullable=True)  # Optional delivery address
    
    # Order number (unique identifier)
    order_number = db.Column(db.String(50), unique=True, nullable=False, index=True)
    
    # Order totals
    subtotal = db.Column(Numeric(10, 2), nullable=False)
    tax = db.Column(Numeric(10, 2), default=0, nullable=False)
    shipping_fee = db.Column(Numeric(10, 2), default=0, nullable=False)
    total = db.Column(Numeric(10, 2), nullable=False)

    # Store credit applied to this order (pre-tax/shipping total + adjustment semantics — see to_dict amount_due)
    store_credit_applied = db.Column(Numeric(10, 2), default=0, nullable=False)

    # Admin adjustment (can be positive or negative)
    # Negative = discount/deduction, Positive = addition/bonus
    adjustment_amount = db.Column(Numeric(10, 2), default=0, nullable=False)
    adjustment_notes = db.Column(db.Text, nullable=True)  # Notes explaining the adjustment
    
    # Points accumulated for this order (1 point per dollar)
    points_earned = db.Column(db.Integer, default=0, nullable=False)
    
    # Delivery method (see constants.status_enums.DeliveryMethod for valid values)
    delivery_method = db.Column(db.String(50), default=DeliveryMethod.PICKUP.value, nullable=False)
    
    # Pickup location (for pickup orders only)
    pickup_location = db.Column(db.String(100), nullable=True)  # e.g., 'markham', 'northyork'

    # Delivery time window: 'afternoon' (13:30-17:30) or 'evening' (17:30-22:00)
    delivery_time_slot = db.Column(db.String(32), nullable=True)
    
    # Payment status (see constants.status_enums.PaymentStatus for valid values)
    payment_status = db.Column(db.String(50), default=PaymentStatus.UNPAID.value, nullable=False)
    payment_method = db.Column(db.String(50), nullable=True)  # 'cash', 'card', 'online', etc.
    payment_date = db.Column(db.DateTime, nullable=True)
    payment_transaction_id = db.Column(db.String(255), nullable=True)

    stripe_customer_id = db.Column(db.String(255), nullable=True)
    stripe_payment_method_id = db.Column(db.String(255), nullable=True)
    stripe_charge_status = db.Column(db.String(32), nullable=True)
    stripe_last_error = db.Column(db.Text, nullable=True)
    stripe_payment_link_url = db.Column(db.String(512), nullable=True)
    stripe_card_brand = db.Column(db.String(32), nullable=True)
    stripe_card_last4 = db.Column(db.String(4), nullable=True)
    stripe_amount_charged = db.Column(Numeric(10, 2), nullable=True)
    
    # Pickup status (kept for backwards compatibility)
    pickup_status = db.Column(db.String(50), default='pending', nullable=False)  # 'pending', 'ready', 'picked_up', 'cancelled'
    pickup_date = db.Column(db.DateTime, nullable=True)
    
    # Order status (see constants.status_enums.OrderStatus for valid values and workflow)
    # Workflow: submitted → confirmed → preparing → ready_for_pickup/out_for_delivery → delivered → completed
    status = db.Column(db.String(50), default=OrderStatus.SUBMITTED.value, nullable=False)
    
    # Delivery assignment (fulfillment / 配货员)
    delivery_handler = db.Column(
        db.String(20),
        default=DeliveryHandler.UNASSIGNED.value,
        nullable=False,
    )
    delivery_assignee_id = db.Column(db.Integer, db.ForeignKey('users.id'), nullable=True, index=True)
    delivery_route_seq = db.Column(db.Integer, nullable=True)
    delivery_photo_url = db.Column(db.String(512), nullable=True)
    delivered_at = db.Column(db.DateTime, nullable=True)
    third_party_note = db.Column(db.String(255), nullable=True)
    delivery_fee_earned = db.Column(Numeric(10, 2), nullable=True)
    # Fee kept off this order's own deal (already invoiced) and owed on a later deal.
    driver_fee_carry_deal_id = db.Column(db.Integer, nullable=True, index=True)
    driver_fee_carry_amount = db.Column(Numeric(10, 2), nullable=True)
    driver_fee_carry_note = db.Column(db.String(255), nullable=True)
    # Set only when the driver taps 确认收款. Not inferred from payment_status.
    cash_collected_on_delivery = db.Column(Numeric(10, 2), nullable=True)

    # Notes
    notes = db.Column(db.Text, nullable=True)
    
    # Soft delete
    deleted_at = db.Column(db.DateTime, nullable=True, index=True)

    # Set when this order was merged into another (see merged_into_order_id on survivor)
    merged_into_order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=True, index=True)
    merged_at = db.Column(db.DateTime, nullable=True)
    
    # Active line items only (soft-deleted rows kept for audit / recovery)
    items = db.relationship(
        'OrderItem',
        backref=backref('order', lazy=True),
        lazy=True,
        cascade='save-update, merge',
        primaryjoin='and_(Order.id == foreign(OrderItem.order_id), OrderItem.deleted_at.is_(None))',
        foreign_keys='OrderItem.order_id',
    )
    all_items = db.relationship(
        'OrderItem',
        lazy=True,
        viewonly=True,
        overlaps='items,order',
        primaryjoin='Order.id == foreign(OrderItem.order_id)',
        foreign_keys='OrderItem.order_id',
    )
    address = db.relationship('Address', backref='orders')
    delivery_assignee = db.relationship(
        'User',
        foreign_keys='Order.delivery_assignee_id',
    )
    merged_into_order = db.relationship(
        'Order',
        remote_side='Order.id',
        foreign_keys='Order.merged_into_order_id',
        backref='merged_source_orders',
    )
    
    def to_dict(self, include_editable=True):
        data = super().to_dict()

        from utils.order_totals import calculate_amount_due
        from utils.order_payment import card_on_file_for_order

        subtotal_f = float(self.subtotal) if self.subtotal is not None else 0.0
        adjustment = float(self.adjustment_amount) if self.adjustment_amount is not None else 0.0
        shipping = float(self.shipping_fee) if self.shipping_fee is not None else 0.0
        base_total = float(self.total) if self.total is not None else 0.0
        credit_applied = float(self.store_credit_applied) if self.store_credit_applied is not None else 0.0
        amount_due = float(calculate_amount_due(self))
        final_total = base_total
        card = card_on_file_for_order(self)

        data.update({
            'user_id': self.user_id,
            'group_deal_id': self.group_deal_id,
            'address_id': self.address_id,
            'order_number': self.order_number,
            'subtotal': subtotal_f,
            'tax': float(self.tax) if self.tax is not None else 0.0,
            'shipping_fee': shipping,
            'total': base_total,
            'adjustment_amount': float(adjustment),
            'adjustment_notes': self.adjustment_notes,
            'final_total': final_total,
            'store_credit_applied': credit_applied,
            'amount_due': amount_due,
            'points_earned': self.points_earned,
            'delivery_method': self.delivery_method,
            'pickup_location': self.pickup_location,
            'delivery_time_slot': self.delivery_time_slot,
            'payment_status': self.payment_status,
            'payment_method': self.payment_method,
            'payment_date': self.payment_date.isoformat() if self.payment_date else None,
            'payment_transaction_id': self.payment_transaction_id,
            'stripe_customer_id': card['stripe_customer_id'],
            'stripe_payment_method_id': card['stripe_payment_method_id'],
            'stripe_charge_status': card['stripe_charge_status'],
            'has_card_on_file': card['has_card_on_file'],
            'stripe_last_error': self.stripe_last_error,
            'stripe_payment_link_url': self.stripe_payment_link_url,
            'stripe_card_brand': card['stripe_card_brand'],
            'stripe_card_last4': card['stripe_card_last4'],
            'stripe_amount_charged': float(self.stripe_amount_charged) if self.stripe_amount_charged is not None else None,
            'stripe_dashboard_url': None,
        })
        try:
            from utils.stripe_client import stripe_dashboard_payment_url
            data['stripe_dashboard_url'] = stripe_dashboard_payment_url(self.payment_transaction_id)
        except Exception:
            pass
        data.update({
            'pickup_status': self.pickup_status,
            'pickup_date': self.pickup_date.isoformat() if self.pickup_date else None,
            'status': self.status,
            'notes': self.notes,
            'delivery_handler': self.delivery_handler or DeliveryHandler.UNASSIGNED.value,
            'delivery_assignee_id': self.delivery_assignee_id,
            'delivery_route_seq': self.delivery_route_seq,
            'delivery_photo_url': self.delivery_photo_url,
            'delivered_at': self.delivered_at.isoformat() if self.delivered_at else None,
            'third_party_note': self.third_party_note,
            'delivery_fee_earned': float(self.delivery_fee_earned) if self.delivery_fee_earned is not None else None,
            'cash_collected_on_delivery': float(self.cash_collected_on_delivery) if self.cash_collected_on_delivery is not None else None,
            'merged_into_order_id': self.merged_into_order_id,
            'merged_at': self.merged_at.isoformat() if self.merged_at else None,
        })
        
        if include_editable:
            from constants.status_enums import OrderStatus
            group_deal = getattr(self, 'group_deal', None)
            data['can_edit_settings'] = OrderStatus.can_user_edit_settings(self.status)
            data['can_edit_products'] = OrderStatus.can_user_edit_products(self.status, group_deal)
            data['is_editable'] = data['can_edit_settings']
            if group_deal and self.status == 'submitted' and group_deal.order_end_date:
                from models.base import utc_now
                if utc_now() > group_deal.order_end_date:
                    data['should_be_confirmed'] = True
        
        return data

class OrderItem(BaseModel):
    """Order Item model - individual items in an order"""
    __tablename__ = 'order_items'
    
    order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=False, index=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False, index=True)
    
    quantity = db.Column(db.Integer, nullable=False, default=1)
    unit_price = db.Column(Numeric(10, 2), nullable=False)
    total_price = db.Column(Numeric(10, 2), nullable=False)
    
    # Final weight for weight-based products (set during pickup)
    final_weight = db.Column(Numeric(10, 3), nullable=True)  # Weight in lb

    # Variant selection (snapshot at order time)
    variant_id = db.Column(db.Integer, db.ForeignKey('product_variants.id'), nullable=True, index=True)
    variant_name = db.Column(db.String(255), nullable=True)
    variant_price_delta = db.Column(Numeric(10, 2), nullable=True)

    # 切分 service (snapshot at order time)
    cutting = db.Column(db.Boolean, default=False, nullable=False)
    cutting_fee = db.Column(Numeric(10, 2), nullable=True)

    # Paid price schedule at the time the line was priced. Later catalog edits
    # do not flow in unless an admin explicitly applies the new price.
    pricing_snapshot = db.Column(JSON, nullable=True)
    # null | locked_old | applied_new
    price_choice = db.Column(db.String(20), nullable=True)

    # Substitute preference and fulfillment
    accept_substitute = db.Column(db.Boolean, nullable=True)
    is_unavailable = db.Column(db.Boolean, default=False, nullable=False)
    cannot_fulfill = db.Column(db.Boolean, default=False, nullable=False)

    deleted_at = db.Column(db.DateTime, nullable=True, index=True)

    source_order_id = db.Column(db.Integer, db.ForeignKey('orders.id'), nullable=True, index=True)
    source_item_id = db.Column(db.Integer, db.ForeignKey('order_items.id'), nullable=True, index=True)

    variant = db.relationship('ProductVariant', foreign_keys=[variant_id])
    source_order = db.relationship('Order', foreign_keys=[source_order_id])
    source_item = db.relationship('OrderItem', foreign_keys=[source_item_id], remote_side='OrderItem.id')

    @classmethod
    def active(cls):
        """SQLAlchemy filter: non-deleted lines."""
        return cls.deleted_at.is_(None)

    @classmethod
    def soft_delete_for_order(cls, order_id, session=None):
        """Soft-delete all active lines on an order (e.g. before replace/merge)."""
        session = session or db.session
        now = utc_now()
        return cls.query.filter(
            cls.order_id == order_id,
            cls.active(),
        ).update({'deleted_at': now}, synchronize_session=False)

    @classmethod
    def get_active(cls, item_id, order_id):
        return cls.query.filter_by(id=item_id, order_id=order_id).filter(cls.active()).first()

    def to_dict(self):
        data = super().to_dict()
        data.update({
            'order_id': self.order_id,
            'product_id': self.product_id,
            'quantity': self.quantity,
            'unit_price': float(self.unit_price) if self.unit_price else None,
            'total_price': float(self.total_price) if self.total_price else None,
            'final_weight': float(self.final_weight) if self.final_weight else None,
            'variant_id': self.variant_id,
            'variant_name': self.variant_name,
            'variant_price_delta': float(self.variant_price_delta) if self.variant_price_delta is not None else None,
            'cutting': bool(self.cutting),
            'cutting_fee': float(self.cutting_fee) if self.cutting_fee is not None else None,
            'pricing_snapshot': self.pricing_snapshot,
            'price_choice': self.price_choice,
            'accept_substitute': self.accept_substitute,
            'is_unavailable': self.is_unavailable,
            'cannot_fulfill': self.cannot_fulfill,
            'deleted_at': self.deleted_at.isoformat() if self.deleted_at else None,
            'source_order_id': self.source_order_id,
            'source_item_id': self.source_item_id,
        })
        return data

