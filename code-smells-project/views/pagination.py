from flask import request


def page_args():
    """Raw (limit, offset) query values; validated by PageLimits.parse in the controllers."""
    return request.args.get("limit"), request.args.get("offset")
