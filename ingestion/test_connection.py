import os
from dotenv import load_dotenv
from supabase import create_client

load_dotenv("../.env")

c = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])
count = c.table("chunks").select("id", count="exact").execute().count
print(f"✅ Conexão OK — {count} chunks no banco")
