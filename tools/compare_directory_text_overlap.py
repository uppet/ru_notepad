"""Report measured A/B wall time, not Windows application acceptance."""
import argparse
import hashlib
import json
from pathlib import Path

from test_directory_text_policy import PIN, TREE, cases, expected_runs, verify


def compare(a,b):
    expected_count=len(list(expected_runs(cases())))
    assert expected_count==4650
    records=[json.loads((path/'receipt.json').read_text(encoding='utf-8')) for path in (a,b)]
    outputs=[]
    for path,row in zip((a,b),records):
        assert (row['compiler'],row['compiler_tree'],row['cases'],row['portable_only'])==(PIN,TREE,expected_count,True)
        fixture=(path/'directory_text_policy.ru').read_bytes()
        assert hashlib.sha256(fixture).hexdigest()==row['fixture_sha256']
        interpreter=(path/'interpreter.log').read_bytes()
        native=(path/'native.log').read_bytes()
        assert interpreter==native, 'Exact backend bytes differ'
        with (path/'native.log').open(encoding='utf-8') as stream:
            native_text=stream.read()
        assert row['output_sha256']==hashlib.sha256(native_text.encode()).hexdigest()
        assert verify(native_text,cases())==expected_count
        timing=row['timing']
        assert timing['clock']=='monotonic_ns'
        assert all(type(value) is int and value>=0 for value in timing['phases_ns'].values())
        assert type(timing['elapsed_ns']) is int and timing['elapsed_ns']>0
        outputs.append(native)
    assert records[0]['fixture_sha256']==records[1]['fixture_sha256'], 'A/B input bytes differ'
    for name in ('src/directory_text.ru','tests/directory_text_policy.ru'):
        assert records[0]['files'][name]==records[1]['files'][name], 'A/B canonical sources differ'
    assert outputs[0]==outputs[1], 'A/B complete outputs differ'
    assert 'overlapping_phases' not in records[0]['timing']
    serial,overlap=[record['timing'] for record in records]
    required={'setup','fixture_generation','command_setup','interpreter','interpreter_verification','build','build_verification','native','native_verification','final_verification'}
    assert set(serial['phases_ns'])==required
    assert set(overlap['phases_ns'])==required|{'interpreter_and_build_wall','pre_native_identity'}
    assert overlap['overlapping_phases']==['interpreter','build','interpreter_and_build_wall']
    for row in (serial,overlap):
        assert row['elapsed_ns']>=max(row['phases_ns'].values())
    assert overlap['phases_ns']['interpreter_and_build_wall']>=max(overlap['phases_ns']['interpreter'],overlap['phases_ns']['build'])
    a_ns,b_ns=[r['timing']['elapsed_ns'] for r in records]
    return {'schema':'directory-text-overlap-experiment-v1','product_acceptance':False,
            'order':['serial','overlap'],'same_runner':True,'compiler':PIN,'compiler_tree':TREE,
            'cases_per_backend_per_variant':expected_count,
            'fixture_sha256':records[0]['fixture_sha256'],'raw_output_sha256':hashlib.sha256(outputs[0]).hexdigest(),
            'serial':records[0]['timing'],'overlap':records[1]['timing'],
            'wall_saved_ns':a_ns-b_ns,'note':'One fixed-order pair; order/cache effects and CPU contention possible.'}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--serial',type=Path,required=True);p.add_argument('--overlap',type=Path,required=True);p.add_argument('--output',type=Path,required=True)
    args=p.parse_args(); receipt=compare(args.serial,args.overlap)
    args.output.write_text(json.dumps(receipt,indent=2)+'\n',encoding='utf-8')
    print(json.dumps(receipt,indent=2))
