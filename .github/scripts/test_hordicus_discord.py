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
if __name__=="__main__":unittest.main()
