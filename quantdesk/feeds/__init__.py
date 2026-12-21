"""Multi-source data layer for the market overview (design: docs/DATA_LAYER.md).

Only scheduled runs fetch; the browser reads static JSON. Everything except ``http.get`` is unit
tested with recorded fixtures.
"""
