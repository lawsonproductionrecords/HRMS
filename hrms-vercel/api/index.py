"""
Vercel Serverless Function entrypoint.
Mangum wraps FastAPI as an AWS Lambda/Vercel-compatible handler.
"""
from mangum import Mangum
from api.app import create_app

app = create_app()

# Vercel calls this handler
handler = Mangum(app, lifespan="off")
