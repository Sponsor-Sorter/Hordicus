import copy
import importlib.util
import json
import unittest
spec=importlib.util.spec_from_file_location("sender", ".github/scripts/hordicus_discord.py")
m=importlib.util.module_from_spec(spec)
spec.loader.exec_module(m)
class Tests(unittest.TestCase):
 def fixture(self):
  tag="v3.1.5";rid=999999
  r={"id":rid,"tag_name":tag,"published_at":"2026-12-05T00:00:00Z","draft":False,"prerelease":True,"name":"Hordicus "+tag+" - Fixture","html_url":"https://github.com/"+m.REPO+"/releases/tag/"+tag,"body":"Complete Windows Unreal playtest. Hordicus-Setup.exe installs Hordicus.exe"}
  names=["Hordicus-Setup.exe","hordicus-update-v1.json","hordicus-update-v1.sha256","hordicus-blob-sha256-"+("a"*64)+".bin"]
  assets=[{"id":i+1,"name":n,"state":"uploaded","size":100,"digest":"sha256:"+("a"*64),"browser_download_url":"https://github.com/"+m.REPO+"/releases/download/"+tag+"/"+n} for i,n in enumerate(names)]
  event={"action":"published","repository":{"full_name":m.REPO},"release":r}
  env={"GITHUB_REPOSITORY":m.REPO,"GITHUB_EVENT_NAME":"release","GITHUB_RUN_ATTEMPT":"1","GITHUB_SHA":"b"*40,"GITHUB_RUN_ID":"123","DISCORD_DOWNLOADS_WEBHOOK":"https://discord.com/api/webhooks/1/fixture","DISCORD_RELEASE_WEBHOOK":"https://discord.com/api/webhooks/2/fixture"}
  return r,assets,event,env
 def transport(self,r,assets,existing=False,fail=None):
  calls=[];messages={};guard=[existing]
  def get(url,method="GET",body=None,github=False):
   calls.append((url,method,body))
   if url==m.API+"/releases/"+str(r["id"]):return copy.deepcopy(r)
   if "/assets?" in url:return copy.deepcopy(assets)
   if url.endswith("/git/refs"):
    if guard[0]:raise m.Stop("existing guard")
    guard[0]=True;return {}
   if "/contents/receipts/" in url:return {"content":{"sha":"c"*40}}
   for index,ch in [("1",m.DOWNLOADS),("2",m.GENERAL)]:
    hook="https://discord.com/api/webhooks/"+index+"/fixture"
    if url==hook:return {"id":index,"type":1,"guild_id":m.GUILD,"channel_id":ch}
    if url==hook+"?wait=true":
     if fail=="ambiguous":raise m.Stop("POST uncertain")
     mid="100"+index
     result={"id":mid,"webhook_id":index,"channel_id":ch,"content":body["content"],"mention_everyone":index=="2","mentions":[],"mention_roles":[]}
     messages[mid]=result
     return copy.deepcopy(result)
    if url.startswith(hook+"/messages/"):
     result=copy.deepcopy(messages[url.rsplit("/",1)[1]])
     if fail=="readback":result["content"]="wrong"
     return result
   raise AssertionError("Unexpected mocked URL")
  return get,calls
 def test_order_mentions_and_links(self):
  r,a,e,env=self.fixture();get,calls=self.transport(r,a)
  result=m.run(e,env,get)
  posts=[x for x in calls if x[1]=="POST" and "?wait=true" in x[0]]
  self.assertEqual(len(posts),2)
  self.assertEqual(posts[0][2]["allowed_mentions"],{"parse":[]})
  self.assertEqual(posts[1][2]["allowed_mentions"],{"parse":["everyone"]})
  self.assertIn(result["downloads"]["message_url"],posts[1][2]["content"])
  self.assertIn(r["html_url"],posts[1][2]["content"])
  self.assertTrue(result["general"]["mention_everyone"])
  self.assertEqual(result["state"],"complete")
 def test_existing_guard_blocks_all_discord_writes(self):
  r,a,e,env=self.fixture();get,calls=self.transport(r,a,True)
  with self.assertRaises(m.Stop):m.run(e,env,get)
  self.assertFalse(any("?wait=true" in x[0] for x in calls))
 def test_ambiguity_and_failed_readback_block_general(self):
  for failure in ["ambiguous","readback"]:
   r,a,e,env=self.fixture();get,calls=self.transport(r,a,fail=failure)
   with self.assertRaises(m.Stop):m.run(e,env,get)
   self.assertEqual(sum("?wait=true" in x[0] for x in calls),1)
 def test_reject_old_draft_nonplaytest_and_bad_assets(self):
  for change in ["old","draft","stable","title","edition","missing","digest","url","blob","date"]:
   r,a,e,env=self.fixture()
   if change=="old":r["tag_name"]="v3.1.4"
   if change=="draft":r["draft"]=True
   if change=="stable":r["prerelease"]=False
   if change=="title":r["name"]="Unexpected"
   if change=="edition":r["body"]="Other game"
   if change=="missing":a.pop(1)
   if change=="digest":a[0]["digest"]=""
   if change=="url":a[0]["browser_download_url"]="https://example.com/file"
   if change=="blob":a[-1]["digest"]="sha256:"+("b"*64)
   if change=="date":r["published_at"]="2026-12-01T00:00:00Z"
   with self.assertRaises(m.Stop):m.validate_release(r,a)
 def test_reject_wrong_repo_reruns_and_event(self):
  for key,value in [("GITHUB_REPOSITORY","other/repo"),("GITHUB_RUN_ATTEMPT","2"),("GITHUB_EVENT_NAME","push")]:
   r,a,e,env=self.fixture();env[key]=value;get,calls=self.transport(r,a)
   with self.assertRaises(m.Stop):m.run(e,env,get)
   self.assertEqual(calls,[])
class OfflineTests(unittest.TestCase):
 transport=Tests.transport
 def fixture(self,docs=True):
  r,a,e,env=Tests.fixture(self);tag="v3.1.6"
  r.update(tag_name=tag,name="Hordicus "+tag+" - Complete Offline Installer Fixture",html_url="https://github.com/"+m.REPO+"/releases/tag/"+tag,body="Complete Windows Unreal playtest. Extract all four ZIPs together, then run Hordicus Setup.exe beside Payload. Existing players use Hordicus.exe for later updates.")
  for asset in a:asset["browser_download_url"]="https://github.com/"+m.REPO+"/releases/download/"+tag+"/"+asset["name"]
  names=["Hordicus-"+tag+"-Offline-Installer-"+str(i)+"-of-4.zip" for i in range(1,5)]
  if docs:names += ["SHA256SUMS.txt","READ-ME-FIRST.txt"]
  for i,name in enumerate(names,100):a.append({"id":i,"name":name,"state":"uploaded","size":100,"digest":"sha256:"+"d"*64,"browser_download_url":"https://github.com/"+m.REPO+"/releases/download/"+tag+"/"+name})
  return r,a,e,env
 def assert_rejected_before_writes(self,r,a,e,env):
  get,calls=self.transport(r,a)
  with self.assertRaises(m.Stop):m.run(e,env,get)
  self.assertFalse(any(method in ("POST","PUT","PATCH","DELETE") for _,method,_ in calls))
 def test_offline_complete_order_links_instructions_and_receipts(self):
  r,a,e,env=self.fixture();a.reverse();get,calls=self.transport(r,a);result=m.run(e,env,get)
  posts=[x for x in calls if x[1]=="POST" and "?wait=true" in x[0]];downloads,general=[p[2]["content"] for p in posts]
  self.assertEqual((m.GUILD,m.DOWNLOADS,m.GENERAL),("1552823658060324974","1552836731919798414","1552836762575835177"))
  self.assertEqual([p[0].split("/webhooks/")[1].split("/")[0] for p in posts],["1","2"])
  self.assertEqual(posts[0][2]["allowed_mentions"],{"parse":[]});self.assertEqual(posts[1][2]["allowed_mentions"],{"parse":["everyone"]})
  self.assertNotIn("@everyone",downloads);self.assertEqual(general.count("@everyone"),1)
  links=[asset["browser_download_url"] for asset in m.offline_archives(r["tag_name"],a)]
  self.assertTrue(all(downloads.count(link)==1 for link in links));self.assertEqual([downloads.index(link) for link in links],sorted(downloads.index(link) for link in links))
  for text in ["ALL FOUR ZIPs","ALL four ZIPs into the same folder","Hordicus Setup.exe","Payload","no game download during local setup","Existing players","Hordicus.exe","later updates"]:self.assertIn(text,downloads)
  self.assertNotIn("**Installer:**",downloads);self.assertIn(result["downloads"]["message_url"],general);self.assertTrue(len(downloads)<=2000 and len(general)<=2000)
  guard=[i for i,c in enumerate(calls) if c[0].endswith("/git/refs")];self.assertEqual(len(guard),1);self.assertEqual(calls[guard[0]][2]["ref"],"refs/tags/hordicus-discord-release-"+str(r["id"]))
  receipts=[json.loads(__import__("base64").b64decode(body["content"])) for url,method,body in calls if "/contents/receipts/" in url]
  self.assertEqual(receipts[0]["state"],"attempt_started");self.assertNotIn("downloads",receipts[0]);self.assertFalse(receipts[1]["downloads"]["verified"]);self.assertTrue(receipts[2]["downloads"]["verified"]);self.assertFalse(receipts[3]["general"]["verified"]);self.assertTrue(receipts[4]["general"]["verified"]);self.assertEqual(receipts[-1]["state"],"complete")
  self.assertEqual(result["state"],"complete")
 def test_optional_docs_and_sanitized_title_fit_discord_limit(self):
  for docs in (False,True):
   with self.subTest(docs=docs):
    r,a,e,env=self.fixture(docs);r["name"]="Hordicus v3.1.6 - "+("@everyone\n*[<name>]"*40);get,calls=self.transport(r,a);m.run(e,env,get)
    posts=[x[2]["content"] for x in calls if "?wait=true" in x[0]]
    self.assertTrue(all(len(p)<=2000 for p in posts));self.assertNotIn("@everyone",posts[0]);self.assertEqual(posts[1].count("@everyone"),1)
 def test_partial_mixed_and_invalid_archive_sets_stop_before_writes(self):
  for change in ["missing","wrong_tag","three_parts","five_parts","zero_index","fifth_index","padded_index","duplicate","wrong_extension","extra_part"]:
   with self.subTest(change=change):
    r,a,e,env=self.fixture();part=next(x for x in a if x["name"].endswith("1-of-4.zip"))
    if change=="missing":a.remove(part)
    if change=="wrong_tag":part["name"]=part["name"].replace("v3.1.6","v3.1.5")
    if change=="three_parts":part["name"]=part["name"].replace("of-4","of-3")
    if change=="five_parts":part["name"]=part["name"].replace("of-4","of-5")
    if change=="zero_index":part["name"]=part["name"].replace("-1-of-","-0-of-")
    if change=="fifth_index":part["name"]=part["name"].replace("-1-of-","-5-of-")
    if change=="padded_index":part["name"]=part["name"].replace("-1-of-","-01-of-")
    if change=="duplicate":a.append(copy.deepcopy(part))
    if change=="wrong_extension":part["name"]=part["name"].replace(".zip",".7z")
    if change=="extra_part":extra=copy.deepcopy(part);extra["name"]=extra["name"].replace("-1-of-","-5-of-");a.append(extra)
    self.assert_rejected_before_writes(r,a,e,env)
 def test_offline_assets_and_optional_docs_metadata_rejected_before_writes(self):
  for asset_name in ["Hordicus-v3.1.6-Offline-Installer-2-of-4.zip","SHA256SUMS.txt","READ-ME-FIRST.txt"]:
   for change in ["state","digest_missing","digest_algorithm","digest_short","url_tag","url_host","id_type","size_zero"]:
    with self.subTest(asset=asset_name,change=change):
     r,a,e,env=self.fixture();asset=next(x for x in a if x["name"]==asset_name)
     if change=="state":asset["state"]="new"
     if change=="digest_missing":asset.pop("digest")
     if change=="digest_algorithm":asset["digest"]="sha512:"+"d"*64
     if change=="digest_short":asset["digest"]="sha256:"+"d"*63
     if change=="url_tag":asset["browser_download_url"]=asset["browser_download_url"].replace("/v3.1.6/","/v3.1.5/")
     if change=="url_host":asset["browser_download_url"]=asset["browser_download_url"].replace("https://github.com/","https://example.com/")
     if change=="id_type":asset["id"]=True
     if change=="size_zero":asset["size"]=0
     self.assert_rejected_before_writes(r,a,e,env)
 def test_bad_webhook_destinations_stop_before_guard_or_posts(self):
  for label,field,value in [("1","guild_id","wrong"),("1","channel_id",m.GENERAL),("2","channel_id",m.DOWNLOADS),("2","id","1"),("1","type",2)]:
   with self.subTest(label=label,field=field):
    r,a,e,env=self.fixture();get,calls=self.transport(r,a)
    def wrapped(url,method="GET",body=None,github=False):
     result=get(url,method,body,github)
     if url=="https://discord.com/api/webhooks/"+label+"/fixture":result[field]=value
     return result
    with self.assertRaises(m.Stop):m.run(e,env,wrapped)
    self.assertFalse(any(method in ("POST","PUT") for _,method,_ in calls))
 def test_offline_existing_guard_and_ambiguous_download_never_retry(self):
  for existing,failure in [(True,None),(False,"ambiguous"),(False,"readback")]:
   with self.subTest(existing=existing,failure=failure):
    r,a,e,env=self.fixture();get,calls=self.transport(r,a,existing,failure)
    with self.assertRaises(m.Stop):m.run(e,env,get)
    self.assertEqual(sum("?wait=true" in url for url,_,_ in calls),0 if existing else 1)
    self.assertEqual(sum(url.endswith("/git/refs") for url,_,_ in calls),1)
 def test_durable_receipt_failure_blocks_next_post_without_retry(self):
  for fail_at,expected_posts in [(1,0),(2,1),(3,1),(4,2)]:
   with self.subTest(receipt=fail_at):
    r,a,e,env=self.fixture();get,calls=self.transport(r,a);writes=[0]
    def wrapped(url,method="GET",body=None,github=False):
     if "/contents/receipts/" in url:
      writes[0]+=1
      if writes[0]==fail_at:raise m.Stop("Mock receipt outcome uncertain")
     return get(url,method,body,github)
    with self.assertRaises(m.Stop):m.run(e,env,wrapped)
    self.assertEqual(writes[0],fail_at);self.assertEqual(sum("?wait=true" in url for url,_,_ in calls),expected_posts)
    self.assertFalse(any(method=="DELETE" for _,method,_ in calls))
 def test_readback_identity_and_mentions_block_general_without_retry(self):
  for field,value in [("id","wrong"),("channel_id",m.GENERAL),("webhook_id","2"),("content","wrong"),("mention_everyone",True),("mentions",[{"id":"42"}]),("mention_roles",["42"])]:
   with self.subTest(field=field):
    r,a,e,env=self.fixture();get,calls=self.transport(r,a)
    def wrapped(url,method="GET",body=None,github=False):
     result=get(url,method,body,github)
     if "/messages/" in url:result[field]=value
     return result
    with self.assertRaises(m.Stop):m.run(e,env,wrapped)
    self.assertEqual(sum("?wait=true" in url for url,_,_ in calls),1)
 def test_general_uncertain_post_never_retries_and_keeps_verified_download_receipt(self):
  r,a,e,env=self.fixture();get,calls=self.transport(r,a);attempts=[0]
  def wrapped(url,method="GET",body=None,github=False):
   if url==env["DISCORD_RELEASE_WEBHOOK"]+"?wait=true":attempts[0]+=1;raise m.Stop("Mock General outcome uncertain")
   return get(url,method,body,github)
  with self.assertRaises(m.Stop):m.run(e,env,wrapped)
  self.assertEqual(attempts[0],1);self.assertEqual(sum("?wait=true" in url for url,_,_ in calls),1)
  last=next(body for url,_,body in reversed(calls) if "/contents/receipts/" in url);receipt=json.loads(__import__("base64").b64decode(last["content"]))
  self.assertTrue(receipt["downloads"]["verified"]);self.assertNotIn("general",receipt);self.assertNotEqual(receipt["state"],"complete")

if __name__=="__main__":unittest.main()
