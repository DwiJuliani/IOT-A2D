"""Klien Uji CoAP (aiocoap): Discovery /.well-known/core, PUT /actuator/siren, Observe & C6 /sensor/battery."""

import argparse
import asyncio
import os

import aiocoap

from stats_utils import parse_core_link_paths


async def run_coap_verification(host: str, port: int, observe_count: int) -> None:
    base = f"coap://{host}:{port}"
    ctx = await aiocoap.Context.create_client_context()

    try:
        # 1. Discovery /.well-known/core
        print(f"=== 1. GET {base}/.well-known/core ===")
        req_wkc = aiocoap.Message(code=aiocoap.GET, uri=f"{base}/.well-known/core")
        resp_wkc = await ctx.request(req_wkc).response
        link_text = resp_wkc.payload.decode("utf-8", errors="replace")
        paths = parse_core_link_paths(link_text)
        print(f"Status: {resp_wkc.code} | Link-Format:\n  {link_text}")
        print(f"Resource terdeteksi: {paths}")
        assert "/sensor/battery" in paths, "Resource C6 /sensor/battery belum terdaftar!"

        # 2. Uji C6 GET /sensor/battery
        print(f"\n=== 2. GET {base}/sensor/battery (Resource C6) ===")
        req_bat = aiocoap.Message(code=aiocoap.GET, uri=f"{base}/sensor/battery")
        resp_bat = await ctx.request(req_bat).response
        print(f"Status: {resp_bat.code} | Payload: {resp_bat.payload.decode()}")

        # 3. Uji PUT /actuator/siren (ON -> OFF)
        print(f"\n=== 3. PUT {base}/actuator/siren ===")
        for desired in ("ON", "OFF"):
            req_put = aiocoap.Message(
                code=aiocoap.PUT,
                uri=f"{base}/actuator/siren",
                payload=desired.encode("utf-8"),
            )
            resp_put = await ctx.request(req_put).response
            print(f"PUT {desired} -> Status: {resp_put.code} | Payload: {resp_put.payload.decode()}")

        # 4. Uji Observe /sensor/temp
        print(f"\n=== 4. OBSERVE {base}/sensor/temp ({observe_count} notifikasi) ===")
        req_obs = aiocoap.Message(code=aiocoap.GET, uri=f"{base}/sensor/temp", observe=0)
        pr = ctx.request(req_obs)
        first_resp = await pr.response
        print(f"[OBSERVE #0] Status: {first_resp.code} | {first_resp.payload.decode()}")

        received = 0
        async for obs_resp in pr.observation:
            received += 1
            print(f"[OBSERVE #{received}] Status: {obs_resp.code} | {obs_resp.payload.decode()}")
            if received >= observe_count:
                pr.observation.cancel()
                break
    finally:
        await ctx.shutdown()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Uji Fungsional CoAP Lab-5 (aiocoap)")
    parser.add_argument("--host", default=os.getenv("COAP_HOST", "coap-server"))
    parser.add_argument("--port", type=int, default=int(os.getenv("COAP_PORT", "5683")))
    parser.add_argument("--observe-count", type=int, default=3)
    args = parser.parse_args()
    asyncio.run(run_coap_verification(args.host, args.port, args.observe_count))
