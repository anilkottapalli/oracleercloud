from __future__ import annotations
import json, re, collections
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC_PATH = ROOT / "data" / "openapi.json"

COMMON_QUERY = {'fields','expand','onlyData','limit','offset','q','finder','orderBy','dependency'}

def infer_module(path, tags, summary, operation_id):
    txt=' '.join([path, ' '.join(tags or []), summary or '', operation_id or '']).lower()
    rules=[
        ('GL', ['journal','ledger','balance','trial','account combination','subledger accounting','daily rate','accountbalances','journalbatches','journallines','accounting period']),
        ('AP', ['invoice','supplier','payment','payables','prepayment','installment','withholding','expense report','expense reports']),
        ('CM', ['bank','cash','reconciliation','statement','cash management','external cash','bank account','cash position','cash bank']),
        ('FA', ['asset','depreciat','fixed assets','asset book','retirement','impairment','cip']),
        ('PO', ['purchase order','purchasing','procurement','requisition','receipt','receiving','purchase to pay'])
    ]
    scores=[]
    for mod, kws in rules:
        score=sum(2 if kw in path.lower() else 1 for kw in kws if kw in txt)
        scores.append((score,mod))
    scores.sort(reverse=True)
    best=scores[0]
    return best[1] if best[0]>0 else 'UNKNOWN'

def first_tag(tags, path):
    if tags: return tags[0]
    seg=path.strip('/').split('/')[0]
    return re.sub(r'(?<!^)(?=[A-Z])',' ',seg).replace('{','').replace('}','')

def resource_name(path):
    for seg in path.strip('/').split('/'):
        if not seg.startswith('{'):
            return seg
    return path.strip('/').split('/')[0]

def extract_schema_refs(obj):
    refs=[]
    if isinstance(obj, dict):
        for k,v in obj.items():
            if k=='$ref' and isinstance(v,str):
                refs.append(v)
            else:
                refs.extend(extract_schema_refs(v))
    elif isinstance(obj, list):
        for x in obj:
            refs.extend(extract_schema_refs(x))
    return refs

def main():
    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    paths = spec["paths"]
    schemas = spec.get("components",{}).get("schemas",{})
    endpoint_registry=[]
    catalog_seed=[]
    filter_registry=[]
    schema_ref_counter=collections.Counter()

    for path, item in paths.items():
        path_params=item.get('parameters',[])
        for method in ['get','post','patch','put','delete']:
            op=item.get(method)
            if not op:
                continue
            tags=op.get('tags',[])
            module=infer_module(path,tags,op.get('summary'),op.get('operationId'))
            params=(path_params or []) + (op.get('parameters') or [])
            query_params=[]; path_params_out=[]; header_params=[]
            for p in params:
                if '$ref' in p:
                    entry={'name':p['$ref'].split('/')[-1],'in':'ref','required':False,'schema':{},'description':p['$ref']}
                else:
                    entry={'name':p.get('name'),'in':p.get('in'),'required':p.get('required',False),'schema':p.get('schema',{}),'description':(p.get('description') or '').strip()[:500]}
                if entry['in']=='query': query_params.append(entry)
                elif entry['in']=='path': path_params_out.append(entry)
                elif entry['in']=='header': header_params.append(entry)
            body_refs=extract_schema_refs(op.get('requestBody',{}))
            resp_refs=extract_schema_refs(op.get('responses',{}))
            for r in body_refs+resp_refs: schema_ref_counter[r]+=1
            business=first_tag(tags,path)
            likely_filters=[qp['name'] for qp in query_params if qp.get('name')]
            desc=(op.get('summary') or op.get('description') or '').strip()
            ep={
                'module': module,'path': path,'method': method.upper(),'resource': resource_name(path),
                'business_object': business,'description': desc[:500],'operation_id': op.get('operationId'),
                'tags': tags,'likely_filters': likely_filters,'query_params': query_params,
                'path_params': path_params_out,'header_params': header_params,
                'request_body_schema_refs': sorted(set(body_refs)),'response_schema_refs': sorted(set(resp_refs)),
                'supports_common_query': sorted([n for n in likely_filters if n in COMMON_QUERY]),
            }
            endpoint_registry.append(ep)
            if method=='get' and module in {'GL','AP','CM','FA','PO'}:
                catalog_seed.append({
                    'module': module,'path': path,'business_object': business,'description': desc[:500],
                    'likely_filters': likely_filters,'method':'GET','operation_id': op.get('operationId'),'tags': tags[:5],
                })
            filter_registry.append({
                'module': module,'path': path,'method': method.upper(),'query_params': query_params,
                'path_params': path_params_out,'supports_q': any(qp.get('name')=='q' for qp in query_params),
                'supports_fields': any(qp.get('name')=='fields' for qp in query_params),
                'supports_expand': any(qp.get('name')=='expand' for qp in query_params),
                'supports_onlyData': any(qp.get('name')=='onlyData' for qp in query_params),
                'supports_finder': any(qp.get('name')=='finder' for qp in query_params),
            })

    seen=set(); dedup=[]
    for item in catalog_seed:
        key=(item['path'], item['module'])
        if key in seen: continue
        seen.add(key); dedup.append(item)

    used_schema_names=sorted({ref.split('/')[-1] for ref in schema_ref_counter if ref.startswith('#/components/schemas/')})
    schema_registry=[]
    for name in used_schema_names:
        sch=schemas.get(name,{})
        props=sch.get('properties',{})
        schema_registry.append({
            'name': name,'type': sch.get('type'),'required': sch.get('required',[]),
            'property_count': len(props) if isinstance(props,dict) else 0,
            'properties': sorted(list(props.keys()))[:50] if isinstance(props,dict) else [],
            'description': (sch.get('description') or '').strip()[:500],
        })

    module_index=collections.defaultdict(lambda:{'endpoint_count':0,'get_count':0,'resources':collections.Counter(),'paths':[]})
    for ep in endpoint_registry:
        mod=ep['module']
        if mod not in {'GL','AP','CM','FA','PO'}: continue
        mi=module_index[mod]
        mi['endpoint_count']+=1
        if ep['method']=='GET': mi['get_count']+=1
        mi['resources'][ep['resource']]+=1
        if len(mi['paths'])<50:
            mi['paths'].append({'path':ep['path'],'method':ep['method'],'resource':ep['resource'],'operation_id':ep['operation_id']})

    module_index_out={}
    for mod,mi in module_index.items():
        module_index_out[mod]={
            'endpoint_count': mi['endpoint_count'],
            'get_count': mi['get_count'],
            'top_resources': mi['resources'].most_common(20),
            'sample_paths': mi['paths'],
        }

    (ROOT/'data'/'oracle_catalog_seed.json').write_text(json.dumps(dedup, indent=2), encoding='utf-8')
    contracts=ROOT/'data'/'contracts'
    contracts.mkdir(parents=True, exist_ok=True)
    (contracts/'oracle_openapi_endpoint_registry.json').write_text(json.dumps(endpoint_registry, indent=2), encoding='utf-8')
    (contracts/'oracle_openapi_filter_registry.json').write_text(json.dumps(filter_registry, indent=2), encoding='utf-8')
    (contracts/'oracle_openapi_schema_registry.json').write_text(json.dumps(schema_registry, indent=2), encoding='utf-8')
    (contracts/'oracle_openapi_module_index.json').write_text(json.dumps(module_index_out, indent=2), encoding='utf-8')
    (contracts/'oracle_openapi_summary.json').write_text(json.dumps({
        'source_title': spec['info']['title'],'source_version': spec['info']['version'],
        'path_count': len(paths),'endpoint_count': len(endpoint_registry),
        'catalog_seed_count': len(dedup),'schema_registry_count': len(schema_registry),
        'modules_indexed': sorted(module_index_out.keys()),
    }, indent=2), encoding='utf-8')
    print('Wrote generated registries.')

if __name__ == '__main__':
    main()
