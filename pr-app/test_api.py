import os
import io
import unittest
import pyotp
os.environ['NODE_ENV']='development'
os.environ['PUBLIC_HOSTNAME']='localhost'
os.environ['SETUP_SECRET']='setup-secret-for-ci-only-not-production-123456'
from server import app

class PortalTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client=app.test_client()
        cls.headers={'Origin':'http://localhost:3000'}

    def req(self,method,path,**kwargs):
        return getattr(self.client,method)(path,headers=self.headers,**kwargs)

    def test_end_to_end(self):
        r=self.req('get','/health')
        self.assertEqual(r.status_code,200,r.get_json())
        state=self.req('get','/api/setup-state').get_json()
        self.assertTrue(state['needs_setup'])
        r=self.req('post','/api/setup',json={'email':'admin@example.org','name':'Test Beheerder','password':'StrongSafePassword1!','secret':os.environ['SETUP_SECRET']})
        self.assertEqual(r.status_code,200,r.get_json())
        self.assertEqual(self.req('post','/api/login',json={'email':'admin@example.org','password':'wrong'}).status_code,401)
        r=self.req('post','/api/login',json={'email':'admin@example.org','password':'StrongSafePassword1!'})
        self.assertEqual(r.status_code,200,r.get_json())
        self.assertEqual(self.req('get','/api/tasks').status_code,428)
        setup=self.req('get','/api/mfa/setup')
        self.assertEqual(setup.status_code,200,setup.get_json())
        otp=pyotp.TOTP(setup.get_json()['secret']).now()
        verified=self.req('post','/api/mfa/verify',json={'code':otp})
        self.assertEqual(verified.status_code,200,verified.get_json())
        self.assertEqual(self.req('post','/api/mfa/verify',json={'code':otp}).status_code,401)
        groups=self.req('get','/api/groups').get_json()['groups']
        self.assertEqual(len(groups),1)
        gr=groups[0]['id']
        r=self.req('post','/api/tasks',json={'title':'Eerste PR-actie','workgroup_id':gr,'owner':'Test','start_date':'2027-01-01','end_date':'2027-02-01','status':'planned','priority':'high','progress':10,'dependencies':[]})
        self.assertEqual(r.status_code,201,r.get_json())
        taskid=r.get_json()['id']
        info=self.req('get','/api/tasks/'+taskid).get_json()['task']
        self.assertEqual(info['start_date'],'2027-01-01')
        self.assertEqual(info['progress'],10)
        data={**info,'title':'Bijgewerkt','progress':40,'dependencies':[]}
        r=self.req('patch','/api/tasks/'+taskid,json=data)
        self.assertEqual(r.status_code,200,r.get_json())
        self.assertEqual(self.req('patch','/api/tasks/'+taskid,json=data).status_code,409)
        r=self.req('post','/api/tasks/'+taskid+'/comments',json={'body':'Eerste notitie'})
        self.assertEqual(r.status_code,201,r.get_json())
        att=(io.BytesIO(b'%PDF-1.4 test'), 'test.pdf')
        r=self.req('post','/api/tasks/'+taskid+'/files',data={'file':att},content_type='multipart/form-data')
        self.assertEqual(r.status_code,201,r.get_json())
        fid=r.get_json()['id']
        self.assertEqual(self.req('get','/api/files/'+fid).data,b'%PDF-1.4 test')
        r=self.req('post','/api/decisions',json={'title':'Website livegang','detail':'Nog te bespreken','workgroup_id':gr})
        self.assertEqual(r.status_code,201,r.get_json())
        did=r.get_json()['id']
        self.assertEqual(self.req('patch','/api/decisions/'+did,json={'status':'approved'}).status_code,200)
        r=self.req('post','/api/invitations',json={'email':'member@example.org','role':'member'})
        self.assertEqual(r.status_code,201,r.get_json())
        from urllib.parse import urlparse,parse_qs
        token=parse_qs(urlparse(r.get_json()['link']).query)['invite'][0]
        self.assertEqual(self.req('get','/api/invite-details?token='+token).status_code,200)
        self.assertEqual(self.req('post','/api/accept-invite',json={'token':token,'name':'PR-lid','password':'StrongSafePassword2!'}).status_code,200)
        # Import preview with previously absent title
        import_csv='source_id;title;group;owner;start_date;end_date;status;progress\nB99;Andere actie;Website;Team;2027-01-10;2027-03-10;planned;0\n'
        r=self.req('post','/api/import/preview',data={'file':(io.BytesIO(import_csv.encode()),'acties.csv')},content_type='multipart/form-data')
        self.assertEqual(r.status_code,200,r.get_json())
        self.assertEqual(r.get_json()['ready'],1,r.get_json())
        r=self.req('post','/api/import/commit',json={'rows':r.get_json()['rows'],'label':'Eerste import','source':'acties.csv'})
        self.assertEqual(r.status_code,200,r.get_json())
        self.assertEqual(r.get_json()['count'],1)
        # Re-importing the same preview must never insert duplicate actions.
        self.assertEqual(self.req('post','/api/import/commit',json={
            'rows':self.req('post','/api/import/preview',
                data={'file':(io.BytesIO(import_csv.encode()),'acties.csv')},
                content_type='multipart/form-data').get_json()['rows'],
            'label':'Dubbele import','source':'acties.csv'}).status_code,400)
        # A forged preview without issues cannot bypass server-side duplicate checks.
        forged={'title':'Bijgewerkt','group_name':'Website','workgroup_id':gr,
                'status':'planned','progress':0,'issues':[]}
        self.assertEqual(self.req('post','/api/import/commit',json={
            'rows':[forged],'label':'Vervalste import','source':'acties.csv'}).status_code,400)
        # Invalid group membership must be rejected even when the preview claims no issues.
        forged['title']='Nieuwe ongeautoriseerde import'
        forged['group_name']='Onbekende werkgroep'
        self.assertEqual(self.req('post','/api/import/commit',json={
            'rows':[forged],'label':'Verkeerde werkgroep','source':'acties.csv'}).status_code,400)
        self.assertEqual(self.req('get','/api/tasks').status_code,200)
        self.assertEqual(self.req('get','/api/export').status_code,200)
        self.assertEqual(self.req('get','/api/audit').status_code,200)
        self.assertEqual(self.req('post','/api/logout').status_code,200)
        self.assertEqual(self.req('get','/api/tasks').status_code,401)
        self.assertEqual(self.req('post','/api/login',json={'email':'member@example.org','password':'StrongSafePassword2!'}).status_code,200)
        self.assertEqual(self.req('get','/api/tasks').status_code,200)
        self.assertEqual(self.req('get','/api/users').status_code,403)
        self.assertEqual(self.req('get','/api/backup.zip').status_code,403)
        # A PR member can change their own password; all existing sessions expire.
        self.assertEqual(self.req('post','/api/password/change',json={
            'current_password':'not-the-password','new_password':'AnotherSafePassword3!'}).status_code,403)
        self.assertEqual(self.req('post','/api/password/change',json={
            'current_password':'StrongSafePassword2!','new_password':'AnotherSafePassword3!'}).status_code,200)
        self.assertEqual(self.req('get','/api/tasks').status_code,401)
        self.assertEqual(self.req('post','/api/login',json={
            'email':'member@example.org','password':'StrongSafePassword2!'}).status_code,401)
        self.assertEqual(self.req('post','/api/login',json={
            'email':'member@example.org','password':'AnotherSafePassword3!'}).status_code,200)
        self.assertEqual(self.req('get','/api/tasks').status_code,200)

if __name__=='__main__':
    unittest.main()
