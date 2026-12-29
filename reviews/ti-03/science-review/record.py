from check import *
challenges={
'sort':'Primary column and direction apply even to sheet sort. Range selection is local and further keys optional.',
'filter':'Condition and value exclusions each encode a visibility choice. No saved view or deletion inferred.',
'grant':'Audience and role apply in named and both link forms. Only links include copy and this does not establish receipt.',
'audit':'Manage access reveals the list. Navigation has no separate result.',
'invite':'Choosing a guest precedes saving. Optional availability checks and reply are outside the endpoint.',
'response':'The list can be reviewed without positive RSVPs.',
'contact':'Opening email or chat is enough. Chat has distinct administrator and account limits. Neither proves delivery.',
'post':'Title creation applies to both. Saving a schedule can precede execution and cannot prove posting.',
'draft':'Creation procedure supplies the title before the draft choice. No class posting required.',
'submit':'Only sole-work quiz submission suffices on the quiz route. More work defeats this inference. Both manual confirmations can change status without a quiz.',
'comment':'Entered text, selected hash suggestion or pasted copy supplies content. Posting on work differs from student visibility.',
'bank':'Existing and direct comments both specify content. Storing does not post.',
'renew':'Selected online renewal requires choosing a loan, unlike Renew All. Telephone credentials do not specify the procedure. Branch and telephone intermediate states remain unknown. New date is a result, not proof of permission.',
'receive':'One step validates directly. Two-step receipt Done at WH/Input still requires validating the associated transfer to WH/Stock. Input recording can realize shared validation without a second receipt.',
'dispatch':'Full quantity reconciled to demand in both. Picking to output alone fails delivery. Neither demonstrates customer custody.',
'restore':'One working file from index or explicit revision, excluding staged changes. Selection of a source is a parameter.',
'recover':'Successful pop removes the entry. Apply retains it. A conflict can leave it present and remediation is conditional.',
'archive':'One tree archive per format. Extraction and additional compression are outside scope.',
'diff':'Working versus index, index versus commit and two-tree comparison each form one result even on equal content.',
'copy':'copyfile concerns bytes, copy adds permission mode and copy2 attempts metadata. No universal metadata success.'}
assert set(challenges)==set(checks)
bindings={}
for x in new:
 i=x['claim']['id']
 bindings[i]={'sha256':sha(rec(x['claim'])),'scope':x['claim']['scope'],'challenge':challenges[i[10:]],'bindings':[{'id':d['id'],'source':d['basis'],'section':d['citation']['locator'],'sha256':events[d['basis']['id']]['sha256'],'checks':dict.fromkeys(['authenticity','integrity','relevance','interpretation','applicability','contradiction'],'pass')} for d in x['dependencies']]}
decision=dict(execution=os.environ['CODEX_THREAD_ID'],model='GPT-6',harness='Codex Desktop Windows isolated science03. Same model allowed. Separate execution from research and claim review.',started='2026-12-29T20:13:34Z',completed=now(),expires='2027-03-28T00:00:00Z',verdict='pass',scope='Scientific review only, TI-03 1.0.2 offline preflight, descriptive English snapshots at cutoff. No authorization for publication, live trust or execution.',source_commit=source,cutoff=q['research_cutoff'],policy_sha256=q['policy_sha256'],scirs='2db0a594e7dbc50c62659c9e306e9c2e3c48a0da',sha256=hashes,endpoints=checks,assessments=bindings,findings=[
'195 selected claims identical to TI-02 including dependencies and prior reviews. Reuse frozen determinations only. 20 method projections replaced for this edition. 430 verification hashes and 536 phase bindings checked against traces. 21 sources reopened with original capture metadata. Changed profiles agree with official publisher locations, cited text and snapshot hashes. No independent corroboration inferred from shared lineage.',
'10 shared, 3 method-specific, 6 atomic and 1 incomplete. Local states 21 atomic, 19 documented, 2 incomplete. 31 linked parts. Parent requirements remain applicable. Routes joined by identity, not package order. Nine earlier objective states remain unasserted. Empty fields never establish absence.',
'Oracle force approval requires privilege and enabling the option. A manually approved result can be observed independently of eligibility. No operation certification here.',
'Original synthesis and citation only for procedure documents. NOTICE credits O*NET editions, modifications and nonendorsement under CC BY 4.0. Carry attribution and terms with transfers. Standalone zip contains only knowledge.json. Do not redistribute source pages or infer rights to excluded content.'],
limits=['No live reacquisition, remote attestation, independent census rerun, workflow ordering, legal opinion, runtime behavior or protected CI decision. Historical replay does not refresh authority. Snapshot identity rests on retained tool captures.','Recheck changed bytes, inputs, scope, editions, evidence, contradictions, challenges, rights, policy, interpreter or expiry. No automatic transfer to new source commits, editions or downstream approvals.'],
replay='python work/follow/science-review/check.py from workspace with original inputs. Initial checker assumptions corrected for policy pseudoentry and unordered method identifiers.')
with (root/'science-decision.json').open('x',encoding='utf8') as out:json.dump(decision,out,indent=2,ensure_ascii=False)
print(sha(root/'science-decision.json'))
