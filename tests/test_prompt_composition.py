"""S4: versioned photo instructions in the existing single generation call."""
from copy import deepcopy
from io import BytesIO
import json
from pathlib import Path
import sys

import pytest
from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts/phase1'))
import assistant_service as app
from maintidoc.assistant.grounding import load_prompts,safe_response,PHOTO_UNKNOWN
from maintidoc.ingestion.model import digest
from test_grounding import SOURCE,ANSWER


def test_all_declared_prompt_assets_exist_and_versions_are_traced():
    prompts,hashes=load_prompts()
    assert set(prompts)=={'answer_v1','visual_analysis_v1','evidence_check_v1'}
    assert hashes=={name:digest((app.ROOT/'prompts'/(name+'.yaml')).read_bytes()) for name in prompts}
    assert (app.ROOT/'prompts/ticket_draft_v1.yaml').is_file()


@pytest.mark.parametrize('mode',['text','document_image','user_photo'])
def test_photo_composition_has_one_chat_and_preserves_text_prompt(mode,tmp_path,monkeypatch):
    prompts,hashes=load_prompts();chats=[]
    image=BytesIO();Image.new('RGB',(2,2)).save(image,format='PNG')
    attachments=[] if mode=='text' else [('PHOTO_UTILISATEUR' if mode=='user_photo' else 'S2',image.getvalue())]
    has_photo=mode=='user_photo'
    answer=safe_response(PHOTO_UNKNOWN,True) if has_photo else deepcopy(ANSWER)
    def api(base,path,body=None,**kwargs):
        if path=='/api/ps':return dict(models=[dict(name=app.MODEL,size=1,size_vram=1)])
        if path=='/api/generate':return {}
        assert path=='/api/chat';chats.append(body)
        return dict(message=dict(content=json.dumps(answer)),total_duration=1)
    monkeypatch.setattr(app,'api',api)
    value,meta=app.generate('Question TEST_ONLY',[SOURCE],attachments,4096,has_photo,tmp_path,candidate_only=True)
    assert value==answer and len(chats)==1 and meta['model_chat_calls']==1
    expected=(prompts['answer_v1']+('\n\n'+prompts['visual_analysis_v1'] if has_photo else '')
              +app.ANSWER_V1_CITATION_RULES)
    assert chats[0]['messages'][0]['content']==expected
    policy=json.loads((tmp_path/'generation-prompt-policy.json').read_text(encoding='utf-8'))
    assert policy==dict(visual_analysis_applied=has_photo,effective_system_sha256=digest(expected.encode('utf-8')),prompt_assets_sha256=hashes)
    assert meta['visual_analysis_applied']==has_photo
    for name,h in hashes.items():assert digest((tmp_path/'generation-prompts'/(name+'.yaml')).read_bytes())==h


def test_compact_documentary_keeps_original_contract(tmp_path,monkeypatch):
    from maintidoc.ingestion.model import IngestionError
    chats=[]
    def api(base,path,body=None,**kwargs):
        if path=='/api/ps':return dict(models=[dict(name=app.MODEL,size=1,size_vram=1)])
        if path=='/api/generate':return {}
        assert path=='/api/chat'
        chats.append(body)
        return dict(message=dict(content=json.dumps(ANSWER)),total_duration=1)
    monkeypatch.setattr(app,'api',api)
    answer,meta=app.generate('Question TEST_ONLY',[SOURCE],[],4096,False,tmp_path,candidate_only=True,
                             compact_documentary=True)
    assert answer==ANSWER and meta['compact_documentary'] is True
    assert chats[0]['format']==app.schema([SOURCE],False)
    assert chats[0]['options']['num_predict']==1100
    system=chats[0]['messages'][0]['content']
    assert system.startswith(load_prompts()[0]['answer_v1']+app.ANSWER_V1_CITATION_RULES)
    assert 'Ne supprime aucune condition' in system
    assert meta['effective_system_sha256']==digest(system.encode('utf-8'))
    with pytest.raises(IngestionError,match='INVALID_REQUEST'):
        app.generate('Question TEST_ONLY',[SOURCE],[('S2',b'image')],4096,False,
                     candidate_only=True,compact_documentary=True)
    with pytest.raises(IngestionError,match='INVALID_REQUEST'):
        app.generate('Question TEST_ONLY',[SOURCE],[],4096,False,compact_documentary=True)
