from apify_client import ApifyClient
import os
from dotenv import load_dotenv
load_dotenv()
apify_client=ApifyClient(os.getenv("APIFY_API_KEY"))


#Fetch Linked in Jobs based on the search query and job location
def fetch_linkedin_jobs(search_query,location="pakistan",rows=60):
    run_input={
        "title":search_query,
        "location":location,
        "rows":rows,
        "proxy":{
            "useApifyProxy":True,
            "apifyProxyGroups":["RESIDENTIAL"],
        }
    }
    run=apify_client.actor("BHzefUZlZRKWxkTck").call(run_input=run_input)
    jobs=list(apify_client.dataset(run["defaultdatasetId"]).iterate_items())
    return jobs

def fetch_naukri_jobs(searchquery,location="india",rows=60):
    run_input={
        "keywords":searchquery,
        "max_jobs":rows,
        "freshness":"all",
        "sortby":"relevance",
        "experience":all

    }
    run=apify_client.actor("alpcnRV9YI9lYVPWk").call(run_input=run_input)
    jobs=list(apify_client.dataset(run[defaultdatasetId]).iterate_items())
    return jobs
