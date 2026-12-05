import json
import re
import time
from datetime import date
import requests
import streamlit as st

st.set_page_config(page_title="UC Smart Service Planner", page_icon="🧭", layout="wide")
SERVICES = [
    {"id":"clean_deep","name":"Bathroom / kitchen deep cleaning","scope":"Deep cleaning; verify exact room and surface inclusions.","alternative":"Daily chores may be better handled by regular help."},
    {"id":"sofa","name":"Sofa / mattress cleaning","scope":"Specialised fabric cleaning; verify material suitability.","alternative":"Simple dusting does not require a professional."},
    {"id":"ac","name":"AC servicing","scope":"Maintenance / inspection; repair may be a separate service.","alternative":"Use brand warranty service when covered."},
    {"id":"plumbing","name":"Plumbing","scope":"Tap, fitting, and pipe-related jobs; confirm visits and parts.","alternative":"A trusted building plumber may be more appropriate for a small task."},
    {"id":"electrical","name":"Electrician","scope":"Professional electrical installation or repairs.","alternative":"Never handle unsafe live wiring yourself."},
    {"id":"carpentry","name":"Carpentry","scope":"Furniture, hinges and fitting work.","alternative":"Use an existing reliable society handyman if suitable."},
    {"id":"pest","name":"Pest control","scope":"Pest-specific treatments; verify safety guidance.","alternative":"Avoid unnecessary repeat treatments."},
    {"id":"salon","name":"Salon / grooming","scope":"At-home grooming; verify exact procedure, minimum order and inclusions.","alternative":"A preferred trusted stylist may be the better choice."},
    {"id":"massage","name":"Massage / wellness","scope":"Non-medical wellness; verify service suitability.","alternative":"Medical concerns are not handled by this service planner."},
    {"id":"repair","name":"Appliance repair","scope":"Inspection / repair as described in official listings.","alternative":"Use manufacturer warranty or AMC when applicable."}
]
CATALOG = {s["id"]:s for s in SERVICES}
CHOICES = [s["name"] for s in SERVICES] + ["Other / not sure"]

st.markdown("""<style>.block-container{max-width:1080px;padding-top:2rem}.hero{padding:24px;border-radius:18px;background:linear-gradient(115deg,rgba(46,124,152,.14),rgba(43,145,100,.07));border:1px solid rgba(120,120,120,.25)}</style>""",unsafe_allow_html=True)
st.markdown("<div class='hero'><small>INDEPENDENT CUSTOMER RESEARCH PROTOTYPE · NOT AN OFFICIAL URBAN COMPANY APP</small><h1>UC Smart Service Planner</h1><p>Explore relevant future services, understand what to choose, and when doing nothing might be better.</p></div>",unsafe_allow_html=True)
st.caption("Real Gemini-powered suggestions · No booking, account access, pricing changes or subscriptions")
with st.sidebar:
    st.header("About this MVP")
    st.write("Tests whether personalised service guidance encourages relevant cross-category discovery and consideration.")
    st.info("Do not enter names, addresses, phone numbers, account credentials, financial or medical details. Text you type is sent to the Gemini API.")
    st.write("This is not connected to UC and cannot confirm actual packages, live prices or availability.")

st.subheader("1. Your situation")
left,right=st.columns(2)
with left:
    previous=st.selectbox("Your most recent Urban Company service",["None / first-time user"]+CHOICES,index=1)
    needs=st.multiselect("Other services you may need",CHOICES,max_selections=5)
    occasion=st.selectbox("What prompted you to think about services?",["Routine upkeep","Hosting / upcoming event","Moving in / out","Seasonal preparation","A problem or breakdown","Just exploring"])
with right:
    when=st.selectbox("When might you need help?",["Not sure","Within 1–2 weeks","Within a month","Within 1–3 months"])
    provider=st.selectbox("Existing alternative?",["None / not sure","Trusted local or society provider","Brand warranty or AMC","Prefer doing it myself"])
    priority=st.selectbox("What is most important?",["Relevant discovery","Clear service scope","Convenience","Trusted provider","No unnecessary expense"])
details=st.text_area("Optional: Describe the need (no identifying information)",max_chars=400,placeholder="Example: Guests visiting next month. Unsure if I need bathroom cleaning or a full-home package.")
profile={"previous":previous,"needs":needs,"occasion":occasion,"timing":when,"alternative":provider,"priority":priority,"details":details.strip()}

def key():
    try:
        return st.secrets.get("GEMINI_API_KEY","")
    except Exception:
        return ""

def models(api_key):
    try:
        response=requests.get("https://generativelanguage.googleapis.com/v1beta/models",params={"key":api_key},timeout=12)
        response.raise_for_status()
        allowed=[m["name"].replace("models/","") for m in response.json().get("models",[]) if "generateContent" in m.get("supportedGenerationMethods",[]) and "flash" in m.get("name","")]
        order=["gemini-3.1-flash-lite","gemini-3-flash","gemini-2.5-flash-lite","gemini-2.5-flash"]
        return ([m for m in order if m in allowed]+[m for m in allowed if m not in order])[:3] or order[:2]
    except requests.RequestException:
        return ["gemini-3.1-flash-lite","gemini-2.5-flash"]

def generate(api_key,profile):
    instruction="""Independent research prototype, not Urban Company. You are a careful, honest customer-side service planning assistant. Use only the user's context and the illustrative service catalogue. Return JSON object with summary string, recommendations array of 0-3 objects (service_id, why_relevant, when_to_consider, what_to_verify, alternative_path — all strings), questions_to_check array of strings and uncertainty string. service_id must exactly match a catalogue ID. Do not invent specific prices, packages, offers, policies, live availability, booking capabilities or required repeat intervals. No discounts, memberships, subscriptions, pricing changes or professional-side actions. Explicitly recognise existing trusted providers, warranty contracts, unnecessary bookings and no-need cases. Suggest only relevant choices; zero recommendations is valid. Never give unsafe repair or medical advice. Timing must come only from the user-provided context, otherwise indicate unknown. Be concise.
INPUT: """+json.dumps({"customer":profile,"illustrative_catalogue":SERVICES},ensure_ascii=False)
    errors=[]
    for model in models(api_key):
        for attempt in range(2):
            try:
                response=requests.post("https://generativelanguage.googleapis.com/v1beta/models/"+model+":generateContent",params={"key":api_key},json={"contents":[{"parts":[{"text":instruction}]}],"generationConfig":{"responseMimeType":"application/json","temperature":0.2,"maxOutputTokens":1600}},timeout=40)
                if response.status_code in (401,403):
                    raise RuntimeError("Gemini authentication failed. Check Streamlit Secrets.")
                if response.status_code in (400,404):
                    errors.append(model+" HTTP "+str(response.status_code))
                    break
                if response.status_code in (429,500,502,503,504):
                    errors.append(model+" HTTP "+str(response.status_code))
                    if attempt==0:
                        time.sleep(2)
                    continue
                response.raise_for_status()
                raw="".join(p.get("text","") for p in response.json()["candidates"][0]["content"]["parts"]).strip()
                if raw.startswith("JSON:"):
                    raw=raw[5:].strip()
                result=json.loads(raw)
                recs=result["recommendations"]
                if not isinstance(result.get("summary"),str) or not isinstance(recs,list) or len(recs)>3:
                    raise ValueError("Invalid response shape")
                if any(not isinstance(rec,dict) or rec.get("service_id") not in CATALOG for rec in recs):
                    raise ValueError("Unknown service category")
                return result,model
            except RuntimeError:
                raise
            except (requests.RequestException,ValueError,KeyError,TypeError,IndexError):
                errors.append(model+" invalid/unavailable response")
                if attempt==0:
                    time.sleep(2)
    raise RuntimeError("The live AI is unavailable. No simulated recommendations were substituted. "+", ".join(errors[-4:]))

if "calls" not in st.session_state:
    st.session_state.calls=0
if "plan" not in st.session_state:
    st.session_state.plan=None

if st.button("Generate my AI service plan",type="primary",use_container_width=True,disabled=st.session_state.calls>=2):
    if not needs and not details.strip() and occasion in ("Routine upkeep","Just exploring"):
        st.warning("Select a potential need or explain your situation so the AI does not invent one.")
    elif not key():
        st.error("App owner: set GEMINI_API_KEY in Streamlit Secrets. There is no fake AI fallback.")
    else:
        st.session_state.calls+=1
        st.session_state.plan=None
        with st.spinner("Analysing your needs and possible alternatives..."):
            try:
                result,model=generate(key(),profile)
                st.session_state.plan={"result":result,"model":model}
            except RuntimeError as error:
                st.error(str(error))
if st.session_state.calls>=2:
    st.caption("Two AI generations per session to limit usage; this is not a global abuse control.")

if st.session_state.plan:
    result=st.session_state.plan["result"]
    st.divider()
    st.subheader("2. Your personalised service plan")
    st.write(result["summary"])
    if not result["recommendations"]:
        st.info("No booking recommendation was justified by your needs. This is a valid outcome.")
    for i,rec in enumerate(result["recommendations"],1):
        item=CATALOG[rec["service_id"]]
        with st.container(border=True):
            st.markdown("#### "+str(i)+". "+item["name"])
            st.write("**Why it could help:** "+str(rec.get("why_relevant","Check relevance.")))
            st.write("**When to consider:** "+str(rec.get("when_to_consider","Only when needed.")))
            st.write("**Verify before choosing:** "+str(rec.get("what_to_verify",item["scope"])))
            st.write("**Alternative / when not to book:** "+str(rec.get("alternative_path",item["alternative"])))
            with st.expander("Illustrative scope"):
                st.write(item["scope"])
                st.write("When it may not be needed: "+item["alternative"])
    if result.get("questions_to_check"):
        st.write("**Questions to check:**")
        for question in result["questions_to_check"][:3]:
            st.write("- "+str(question))
    st.caption("Gemini model: "+st.session_state.plan["model"]+". "+str(result.get("uncertainty","Verify categories and scope against current official listings.")))
    st.link_button("Check official Urban Company services","https://www.urbancompany.com/",use_container_width=True)
    st.download_button("Download AI plan",json.dumps(result,indent=2,ensure_ascii=False),"uc_service_plan.json","application/json")

st.divider()
st.subheader("3. Evaluate the prototype")
st.write("For a genuine user test, record feedback after using the AI plan. Feedback is not sent automatically; download to share with the researcher voluntarily.")
with st.form("feedback"):
    relevance=st.slider("How relevant and clear was the guidance?",1,5,3)
    discovered=st.radio("Did you discover a relevant category you hadn't considered?",["Yes","No","Not sure"],horizontal=True)
    consider=st.radio("Would you consider checking UC when this need occurs?",["Yes","No","Not sure"],horizontal=True)
    action=st.radio("Your next action",["Check a service on UC","Use my existing provider","Wait until a need arises","No action / not useful"])
    comment=st.text_area("What was inaccurate, unnecessary or missing?",max_chars=350)
    submit=st.form_submit_button("Prepare test feedback")
if submit:
    st.session_state.feedback={"relevance_1_to_5":relevance,"discovered_new_category":discovered,"consider_uc":consider,"next_action":action,"comment":comment,"ai_plan_seen":bool(st.session_state.plan),"date":date.today().isoformat()}
if "feedback" in st.session_state:
    st.download_button("Download user test feedback",json.dumps(st.session_state.feedback,indent=2),"uc_mvp_feedback.json","application/json")
st.caption("Independent student research prototype, not affiliated with Urban Company. AI outputs are not verified service listings.")
