"""The public surface of the fulfilment context: everything other parts may import."""

from .model import (  # noqa: F401
    MOCKUP_DONE, MOCKUP_FAILED, MOCKUP_WORKING, CatalogProduct, ColorOption, EventKind, MockupResult, OrderLine,
    OrderRequest, PrintArea, PrintBox, PrintFile, Preview, ProductRecord, ProductSpec, ProductVariant, Recipient,
    SizeMatch, SubmittedOrder, SupplierEvent, VariantSpec,
)
from .ports import Supplier, SupplierError  # noqa: F401
