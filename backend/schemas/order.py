"""Order request/response schemas"""
from marshmallow import Schema, fields, validate, validates, ValidationError, post_load, EXCLUDE
from constants.status_enums import DeliveryMethod, PaymentMethod
from utils.delivery_time_slots import VALID_DELIVERY_TIME_SLOTS


class OrderItemSchema(Schema):
    """Schema for order item in request"""
    id = fields.Integer(allow_none=True, validate=validate.Range(min=1))
    product_id = fields.Integer(required=True, validate=validate.Range(min=1))
    quantity = fields.Integer(required=True, validate=validate.Range(min=1))
    pricing_type = fields.String(missing='per_item', validate=validate.OneOf(['per_item', 'weight_range', 'unit_weight', 'bundled_weight']))
    variant_id = fields.Integer(
        allow_none=True,
        validate=validate.Range(min=1),
        metadata={'note': '商品有选项时必填，填选项 id，不要填选项名字。'},
    )
    accept_substitute = fields.Boolean(allow_none=True)
    cutting = fields.Boolean(missing=False)
    
    class Meta:
        unknown = EXCLUDE


class AdminOrderItemAvailabilitySchema(Schema):
    """Schema for admin marking order item availability"""
    is_unavailable = fields.Boolean(required=True)
    cannot_fulfill = fields.Boolean(allow_none=True)

    class Meta:
        unknown = EXCLUDE


class AdminOrderItemSubstituteSchema(Schema):
    """Schema for admin updating accept/decline substitute on a line"""
    accept_substitute = fields.Boolean(required=True)

    class Meta:
        unknown = EXCLUDE


class AdminProductFulfillmentSchema(Schema):
    """Bulk mark all lines for a product in a group deal unavailable/available"""
    is_unavailable = fields.Boolean(required=True)

    class Meta:
        unknown = EXCLUDE


class AdminOrderItemSchema(OrderItemSchema):
    """Admin / fulfillment order item update — may set weight and unavailable flag"""
    final_weight = fields.Float(allow_none=True, validate=validate.Range(min=0))
    is_unavailable = fields.Boolean(allow_none=True)


class CreateOrderSchema(Schema):
    """Schema for creating a new order. draft=true creates a checkout draft."""
    group_deal_id = fields.Integer(required=True, validate=validate.Range(min=1))
    items = fields.List(fields.Nested(OrderItemSchema), required=True, validate=validate.Length(min=1))
    delivery_method = fields.String(missing=DeliveryMethod.PICKUP.value, validate=validate.OneOf(DeliveryMethod.get_all_values()))
    address_id = fields.Integer(allow_none=True, validate=validate.Range(min=1))
    pickup_location = fields.String(allow_none=True, validate=validate.Length(max=100))
    payment_method = fields.String(missing=PaymentMethod.CASH.value, validate=validate.OneOf(PaymentMethod.get_all_values()))
    notes = fields.String(allow_none=True, validate=validate.Length(max=1000))  # User custom notes
    referral_code = fields.String(allow_none=True, validate=validate.Length(max=32))
    store_credit_to_apply = fields.Decimal(places=2, allow_none=True, as_string=True)
    delivery_consent = fields.Boolean(missing=False)
    delivery_time_slot = fields.String(
        allow_none=True,
        validate=validate.OneOf(list(VALID_DELIVERY_TIME_SLOTS)),
    )
    draft = fields.Boolean(missing=False)
    
    @validates('items')
    def validate_items(self, value):
        if not value or len(value) == 0:
            raise ValidationError('At least one item is required')
    
    @post_load
    def validate_delivery_address(self, data, **kwargs):
        """Validate address_id when delivery (skipped for draft create)."""
        if data.get('draft'):
            return data
        if data.get('delivery_method') == DeliveryMethod.DELIVERY.value:
            if not data.get('address_id'):
                raise ValidationError('address_id is required for delivery')
        return data
    
    class Meta:
        unknown = EXCLUDE


class UpdateOrderSchema(Schema):
    """Schema for updating an existing order. Omit items for settings-only.

    Only keys present in the request body are applied by the route —
    marshmallow missing= defaults must not wipe omitted fields.
    """
    items = fields.List(fields.Nested(OrderItemSchema), allow_none=True)
    delivery_method = fields.String(allow_none=True, validate=validate.OneOf(DeliveryMethod.get_all_values()))
    address_id = fields.Integer(allow_none=True, validate=validate.Range(min=1))
    pickup_location = fields.String(allow_none=True, validate=validate.Length(max=100))
    payment_method = fields.String(allow_none=True, validate=validate.OneOf(PaymentMethod.get_all_values()))
    notes = fields.String(allow_none=True, validate=validate.Length(max=1000))  # User custom notes
    referral_code = fields.String(allow_none=True, validate=validate.Length(max=32))
    store_credit_to_apply = fields.Decimal(places=2, allow_none=True, as_string=True)
    delivery_consent = fields.Boolean()
    delivery_time_slot = fields.String(
        allow_none=True,
        validate=validate.OneOf(list(VALID_DELIVERY_TIME_SLOTS)),
    )
    
    @validates('items')
    def validate_items(self, value):
        if value is None or len(value) == 0:
            return
        if any(not item for item in value):
            raise ValidationError('Invalid item')
    
    @post_load
    def validate_delivery_address(self, data, **kwargs):
        """Validate address_id when delivery_method is present and delivery."""
        if data.get('delivery_method') == DeliveryMethod.DELIVERY.value:
            if 'address_id' in data and not data.get('address_id'):
                raise ValidationError('address_id is required for delivery')
        return data
    
    class Meta:
        unknown = EXCLUDE


class SubmitOrderSchema(Schema):
    """Finalize a draft order (settings + promote to submitted)."""
    delivery_method = fields.String(required=True, validate=validate.OneOf(DeliveryMethod.get_all_values()))
    address_id = fields.Integer(allow_none=True, validate=validate.Range(min=1))
    pickup_location = fields.String(allow_none=True, validate=validate.Length(max=100))
    payment_method = fields.String(required=True, validate=validate.OneOf(PaymentMethod.get_all_values()))
    notes = fields.String(allow_none=True, validate=validate.Length(max=1000))
    referral_code = fields.String(allow_none=True, validate=validate.Length(max=32))
    store_credit_to_apply = fields.Decimal(places=2, allow_none=True, as_string=True)
    delivery_consent = fields.Boolean(missing=False)
    delivery_time_slot = fields.String(
        allow_none=True,
        validate=validate.OneOf(list(VALID_DELIVERY_TIME_SLOTS)),
    )

    @post_load
    def validate_delivery_address(self, data, **kwargs):
        if data.get('delivery_method') == DeliveryMethod.DELIVERY.value:
            if not data.get('address_id'):
                raise ValidationError('address_id is required for delivery')
        return data

    class Meta:
        unknown = EXCLUDE


class UpdateOrderWeightsSchema(Schema):
    """Schema for updating order item weights (admin only)"""
    items = fields.List(
        fields.Dict(keys=fields.Str(), values=fields.Raw()),
        required=True,
        validate=validate.Length(min=1)
    )
    
    @validates('items')
    def validate_items_structure(self, value):
        """Validate each item has item_id and final_weight"""
        for item in value:
            if 'item_id' not in item:
                raise ValidationError('Each item must have item_id')
            if 'final_weight' not in item or item['final_weight'] is None:
                raise ValidationError('Each item must have final_weight')
    
    class Meta:
        unknown = EXCLUDE


class AdminCreateOrderSchema(Schema):
    """Admin creates an order for an existing customer. Group deal status is not checked."""
    user_id = fields.Integer(required=True, validate=validate.Range(min=1))
    group_deal_id = fields.Integer(required=True, validate=validate.Range(min=1))
    items = fields.List(fields.Nested(OrderItemSchema), required=True, validate=validate.Length(min=1))
    delivery_method = fields.String(missing=DeliveryMethod.PICKUP.value, validate=validate.OneOf(DeliveryMethod.get_all_values()))
    address_id = fields.Integer(allow_none=True, validate=validate.Range(min=1))
    pickup_location = fields.String(
        allow_none=True,
        validate=[validate.Length(max=100), validate.OneOf(['markham'])],
        metadata={'note': '只有万锦（Woodbine Ave & 16th Avenue）。可不填，不填就是万锦。不要问用户选点。'},
    )
    payment_method = fields.String(missing=PaymentMethod.CASH.value, validate=validate.OneOf(PaymentMethod.get_all_values()))
    notes = fields.String(allow_none=True, validate=validate.Length(max=1000))
    delivery_time_slot = fields.String(
        allow_none=True,
        validate=validate.OneOf(list(VALID_DELIVERY_TIME_SLOTS)),
    )

    @validates('items')
    def validate_items(self, value):
        if not value:
            raise ValidationError('At least one item is required')

    @post_load
    def validate_delivery_address(self, data, **kwargs):
        if data.get('delivery_method') == DeliveryMethod.DELIVERY.value and not data.get('address_id'):
            raise ValidationError('address_id is required for delivery')
        return data

    class Meta:
        unknown = EXCLUDE


class AdminUpdateOrderSchema(Schema):
    """Schema for admin updating order items"""
    items = fields.List(fields.Nested(AdminOrderItemSchema), required=True, validate=validate.Length(min=1))
    payment_method = fields.String(allow_none=True, validate=validate.OneOf(PaymentMethod.get_all_values()))
    delivery_method = fields.String(allow_none=True, validate=validate.OneOf(DeliveryMethod.get_all_values()))
    address_id = fields.Integer(allow_none=True, validate=validate.Range(min=1))
    pickup_location = fields.String(allow_none=True, validate=validate.Length(max=100))
    delivery_time_slot = fields.String(
        allow_none=True,
        validate=validate.OneOf(list(VALID_DELIVERY_TIME_SLOTS)),
    )
    notes = fields.String(allow_none=True, validate=validate.Length(max=500))
    
    class Meta:
        unknown = EXCLUDE

