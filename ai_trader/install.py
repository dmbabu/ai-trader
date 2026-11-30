import frappe

from ai_trader.engine.instruments import DEFAULT_INSTRUMENTS
from ai_trader.trading import ASSET_CLASS

_CLASS_LABEL = {v: k for k, v in ASSET_CLASS.items()}


def after_install():
    for inst in DEFAULT_INSTRUMENTS:
        if frappe.db.exists("Trading Instrument", inst.key):
            continue
        frappe.get_doc({
            "doctype": "Trading Instrument",
            "instrument_key": inst.key,
            "instrument_type": inst.type.title(),
            "asset_class": _CLASS_LABEL[inst.asset_class],
            "pair": inst.pair or None,
            "symbol": inst.symbol or None,
            "exchange": inst.exchange,
            "currency": inst.currency,
            "multiplier": inst.multiplier,
            "enabled": 1,
        }).insert(ignore_permissions=True)

    # Save the singles once so their defaults are stored.
    for single in ("Trading Settings", "Risk Profile"):
        doc = frappe.get_single(single)
        doc.flags.ignore_mandatory = True
        doc.save(ignore_permissions=True)
    frappe.db.commit()
