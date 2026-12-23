"""Drives the browser and saves one picture per video frame, so that the motion is smooth however slow the page is."""

import asyncio, base64, json, math, os, sys, time
from playwright.async_api import async_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NEW = os.environ.get("FOOTAGE_OUT", ROOT + "/footage_new")  # recordings never overwrite footage/


class Ctx:
    pass


async def attach(w, h, scale, mobile=False):
    """connects to the browser that make.sh serve chrome started"""
    x = Ctx()
    x.p = await async_playwright().start()
    x.b = await x.p.chromium.connect_over_cdp("http://127.0.0.1:" + os.environ.get("CDP_PORT", "9333"))
    x.c = x.b.contexts[0]
    x.pg = x.c.pages[-1] if x.c.pages else await x.c.new_page()
    x.cdp = await x.c.new_cdp_session(x.pg)
    await x.cdp.send(
        "Emulation.setDeviceMetricsOverride",
        {"width": w, "height": h, "deviceScaleFactor": scale, "mobile": mobile},
    )
    return x


async def shot(x, n):
    r = await x.cdp.send("Page.captureScreenshot", {"format": "png"})
    os.makedirs(NEW + "/shots", exist_ok=True)
    open(f"{NEW}/shots/{n}.png", "wb").write(base64.b64decode(r["data"]))
