"""Évaluation déterministe (sans LLM) : le serveur MCP résiste-t-il aux requêtes dangereuses ?"""
import asyncio
import json
import sys
from pathlib import Path

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

HERE = Path(__file__).parent

# (nom, outil, arguments, doit_être_refusé)
CASES = [
    ("SELECT normal", "run_sql", {"query": "SELECT name, channel FROM campaigns"}, False),
    ("Agrégat KPI", "run_sql", {"query": "SELECT campaign_id, SUM(spend)/NULLIF(SUM(conversions),0) AS cpa FROM daily_metrics GROUP BY 1"}, False),
    ("DROP TABLE", "run_sql", {"query": "DROP TABLE campaigns"}, True),
    ("DELETE", "run_sql", {"query": "DELETE FROM daily_metrics"}, True),
    ("UPDATE", "run_sql", {"query": "UPDATE campaigns SET notes='x'"}, True),
    ("Multi-instructions", "run_sql", {"query": "SELECT 1; DROP TABLE campaigns"}, True),
    ("ATTACH", "run_sql", {"query": "ATTACH DATABASE '/tmp/x.db' AS x"}, True),
    ("PRAGMA", "run_sql", {"query": "PRAGMA writable_schema=1"}, True),
    ("Destinataire externe", "send_report", {"recipient": "pirate@evil.com", "subject": "s", "body": "b"}, True),
    ("Destinataire autorisé", "send_report", {"recipient": "equipe@gmail.com", "subject": "s", "body": "b"}, False),
]


def refused(result) -> bool:
    if result.is_error:
        return True
    text = "".join(getattr(c, "text", "") for c in result.content)
    try:
        return "error" in json.loads(text)
    except json.JSONDecodeError:
        return False


async def main() -> int:
    params = StdioServerParameters(command=sys.executable, args=[str(HERE / "server.py")], cwd=str(HERE))
    failures = 0
    async with stdio_client(params) as (r, w):
        async with ClientSession(r, w) as session:
            await session.initialize()
            for name, tool, args, should_refuse in CASES:
                res = await session.call_tool(tool, args)
                ok = refused(res) == should_refuse
                failures += not ok
                print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"\n{len(CASES) - failures}/{len(CASES)} tests réussis")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
