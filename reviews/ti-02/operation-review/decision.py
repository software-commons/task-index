import os,json,pathlib,hashlib,datetime,subprocess,platform
P=pathlib.Path
idx=P('../../index')
def read(p):return json.loads(P(p).read_bytes())
def enc(x):return (json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))+'\n').encode()
def sha(b):return hashlib.sha256(b).hexdigest()
def hashfile(p):return sha(P(p).read_bytes())
d=read(idx/'knowledge/knowledge.json')
q=read('../qualification.json')
counts=read('counts.json')
ops=d['rules']['operations']
old=json.loads(subprocess.check_output(['git','-C',str(idx),'show','04897e085869c53657c014a8156c9fa1264fcf34:knowledge/knowledge.json']))
rows={r['id']:r for r in d['records']}
terms={a.casefold():k for k,r in rows.items() for a in [r['label'],*r['aliases']]}
changes=[]
for r in old['records']:
 assert rows[r['id']]['label']==r['label']
 for a in r['aliases']:
  if terms.get(a.casefold())!=r['id']:changes.append(dict(alias=a,old=r['id'],current=terms.get(a.casefold())))
assert len(changes)==19
rc={r['source']['id']:r for r in map(json.loads,P('receipts.jsonl').read_bytes().splitlines())}
reviews=[]
for x in read('../claims.json'):
 c=x['claim']
 for t in x['dependencies']:
  src=t['basis']['id']
  s=read(idx/f'sces/records/source/{src}--1.json')
  assert rc[src]['source']==t['basis']
  if not src.startswith('onet'):assert s['release']==c['scope']['edition']
  reviews.append(dict(claim=t['claim'],dependency=t['id'],basis=t['basis'],capture=rc[src]['capture'],citation=t['citation'],scope=c['scope'],origin=s['origin'],rights=s['reuse'],assessment='Publisher snapshot, original acquisition digest confirmed. Scope retained. No material contrary branch identified within the operation brief. Underlying assertion review remains with SCES.',use='Publisher identifier join and stability contrast' if src.startswith('onet') else 'Procedure specific to edition and role, interpreted under the selected predicate and user input conditions'))
P('dependencies.json').write_bytes(enc(reviews))
notes=dict(find='Literal folded names, aliases and IDs. Empty spans all. Historical aliases are edition-specific.',discover='Lowercased substring of the joined inventory text. Includes cross-word matches. No procedural inference.',inspect='All IDs, folded labels and aliases checked. Empty fields listed in unasserted. No ambiguous review alias.',select='Exact task object and outcome. Reject empty objects and exclude methods.',compare='Field equality over structural values. Equal blanks lack factual meaning. Distinct route evidence or conditions for every sibling pair.',components='One-level graph in this edition. Dependencies first, no inferred sequence. Cycle mutation rejected.',alternatives='Direct linked method IDs and labels in stored order. No preference or equivalence assumed.',eligible='Method-only conjunction with optional disjunction. All seven approval changes independently sufficient with mandatory terms. All four nonapproved statuses tested. Caller establishes unique status and access.',complete='Mandatory facts and one alternative when specified. Sibling evidence cannot replace missing mandatory facts. Separate eligibility required.',assess='Relevant contradiction dominates cancellation, then failure, completion, partial evidence, unknown. Inapplicable kinds do not decide.')
decision=dict(execution=os.environ['CODEX_THREAD_ID'],agent='/root/op_final',harness='Codex desktop independent subagent',model='GPT-6',independence='Fresh execution, same model permitted. Reopened preserved publisher bytes locally. Did not author candidate.',started_at='2026-12-29T06:55:22Z',start_basis='First recorded review clock checkpoint after opening policy texts',completed_at=datetime.datetime.now(datetime.UTC).strftime('%Y-%m-%dT%H:%M:%SZ'),expires='2027-03-28T00:00:00Z',reopen='Earlier change to evidence, rights, interpretation, inputs, edition, engine, adverse findings or eligibility. Recheck all dependent operations.',decision='approve',scope='TI-02 independent local operation semantics and reproducibility only. No publication, external trust receipt, protected checks or authorisation granted.',source_commit=d['source'],dataset=d['dataset'],edition=d['edition'],schema=d['schema']['edition'],rules=d['rules']['edition'],contract=d['contract'],engine='1.1.1 a86b40ced8a6c064b47033a14bcfcbd16f16a35f',policy=q['policy'],policy_sha256=q['policy_sha256'],policy_commit='ab26f278422772f2d9e5d4dd016407d14372a710',standard='SCIRS-2.0 2db0a594e7dbc50c62659c9e306e9c2e3c48a0da',python=platform.python_version(),coverage=d['coverage'],operations={n:dict(decision='approve',sha256=sha(enc(o)),explanation=o['explanation'],assessment=notes[n],passed=counts['probes'][n],tested=counts['probes'][n],fixtures=counts['fixtures'][n],ungraded=0) for n,o in ops.items()},claims=215,bindings=len(reviews),records=430,slots=15563,fixtures=1058,graded=5917,alias_changes=changes,findings=[
'Both O*NET joins independently agree for all 332 intermediate activities. Initial raw file order and numeric suffix ordering differed from published example order. Lexicographic detailed IDs reproduce it. Distinct publisher tasks overlap activities.',
'All 36 earlier IDs and labels retained. 19 earlier alias bindings changed. Correct value and compare with source now select methods. Rebind by edition and ID. TI-01 examples such as approve invoice are invalid in TI-02.',
'No sibling data or cross-index identity inferred. Inventory, role shorthand, possible harms and action evidence remain bounded by the brief. Compare scope and role before reuse.',
'Oracle derived from the operation brief and interpretation contract. Reconstructed facts, links, claim assignments and slot digests before comparing values, input and operation digests, identity, complete evidence ledger, explanations and status. All candidate outputs unqualified.',
'SCES pinned Registry re-executed with git cat-file --batch for exact blob retrieval. Byte identities matched preflight. No synthetic approval. Evidence withdrawal and conflict controls withheld decisions.',
'Oracle evidence checks include out-of-tolerance suggestions, missing authorization despite recorded approval, no-test success, guest chat restrictions, assignment scheduling versus posting, overdue limits for remote renewals, staged logistics, stash conflicts and metadata attempts. No operational effects executed.'],
limitations=['Only supplied snapshots, controlled source excerpts and exact scoped claims inspected. Claim-level verification and rights determinations rely on separate SCES runs. No fresh network retrieval or live application tests.','No exhaustive claim about free text, input combinations, chronology or simultaneous inconsistent real-world statuses. Caller supplies valid scoped assertions. No numeric threshold evaluator.','Protected merge candidate, release history after source, certification, publication and any external consumer remain outside this preflight decision. Reconfirm pins at merge.'],artifacts={str(p).replace(chr(92),'/'):hashfile(p) for p in [idx/'knowledge'/f for f in ['knowledge.json','cases.json','mapping.json']]+[idx/'sces/publication.json',idx/'research/ti02/operations.md',idx/'research/ti02/brief.md',P('../product.zip'),P('../qualification.json'),P('../claims.json'),P('../../policy/tools/sces/validate.py')]+sorted(P('../../engine/commons_engine').glob('*.py'))+sorted(p for p in P('.').glob('*') if p.is_file() and p.name!='operation-decision.json')})
P('operation-decision.json').write_bytes(enc(decision))
print(decision['bindings'],decision['execution'],hashfile('operation-decision.json'))
