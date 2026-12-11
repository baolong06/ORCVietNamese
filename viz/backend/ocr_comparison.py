"""Read completed visual-only models and training progress without exposing logs or paths."""
import json
import os
from pathlib import Path

ROOT=Path(__file__).resolve().parents[2]
CATALOG={
    'crnn_lstm_v1':'CNN–BiLSTM–CTC', 'crnn_gru_v1':'CNN–BiGRU–CTC',
    'cnn_tcn_v1':'CNN–TCN–CTC', 'cnn_transformer_v1':'CNN–Transformer–CTC',
}
FULL_CATALOG={
    'crnn_lstm_v1': CATALOG['crnn_lstm_v1'],
    'crnn_gru_v1': CATALOG['crnn_gru_v1'],
    'context_htr_v1': 'ContextHTR',
    'cnn_tcn_v1': CATALOG['cnn_tcn_v1'],
    'htr_convtext_v1': 'HTR–ConvText',
    'cnn_transformer_v1': CATALOG['cnn_transformer_v1'],
}


def read_json(path):
    try:
        return json.loads(path.read_text(encoding='utf-8'))
    except (OSError,ValueError):
        return {}


def suite_root():
    path=Path(os.getenv('OCR_BASELINE_SUITE', str(ROOT/'models/full-corpus-20261208')))
    return path if path.is_absolute() else ROOT/path


def approved_bundle(model_type):
    root=suite_root()
    run=root/model_type
    protocol=read_json(root/'protocol.json')
    provenance=read_json(run/'provenance.json')
    result=read_json(run/'result.json')
    deployment=read_json(run/'deployment.json')
    if protocol.get('version')==2:
        if (model_type not in FULL_CATALOG or protocol.get('smoke') is not False
                or provenance.get('model_type')!=model_type or provenance.get('arguments',{}).get('smoke') is not False
                or provenance.get('data_summary')!=protocol.get('dataset_summary')
                or result.get('full_corpus') is not True or result.get('status')!='completed'
                or result.get('llm') is not False or result.get('language_model') is not False
                or result.get('batch_single_mismatches')!=0 or result.get('official_test_evaluated') is not True
                or result.get('test_provenance',{}).get('manifests_sha256')!=protocol.get('manifest_sha256')
                or result.get('test_provenance',{}).get('checkpoint_sha256')!=deployment.get('checkpoint_sha256')
                or not deployment.get('checkpoint_sha256') or not (run/'best.pdparams').is_file()):return None
        return {'run_dir':str(run),'checkpoint_sha256':deployment['checkpoint_sha256'],'epoch':deployment['selected_epoch'],
                'type':model_type,'algo':FULL_CATALOG[model_type],'shape':'1,80,1536','visual_only':True,
                'input_pipeline':'paragraph_row_ctc_v1',
                'supports_llm':model_type=='crnn_lstm_v1',
                'llm_context_distillation':result.get('llm_context_distillation',False)}
    if (model_type not in CATALOG or protocol.get('smoke') is not False
            or provenance.get('model_type')!=model_type or provenance.get('arguments',{}).get('smoke') is not False
            or provenance.get('manifest_sha256')!=protocol.get('manifest_sha256')
            or result.get('status')!='completed' or result.get('llm') is not False
            or result.get('language_model') is not False or result.get('batch_single_mismatches')!=0
            or result.get('official_test_evaluated') is not True
            or result.get('official_test_provenance',{}).get('manifest_sha256')!=protocol.get('test_manifest_sha256')
            or result.get('official_test_provenance',{}).get('checkpoint_sha256')!=deployment.get('checkpoint_sha256')
            or not deployment.get('checkpoint_sha256') or not (run/'best.pdparams').is_file()):
        return None
    return {'run_dir':str(run),'checkpoint_sha256':deployment['checkpoint_sha256'],
            'epoch':deployment['selected_epoch'],'type':model_type,'algo':CATALOG[model_type],
            'shape':'1,80,1536','visual_only':True}


def available_models():
    catalog=FULL_CATALOG if read_json(suite_root()/'protocol.json').get('version')==2 else CATALOG
    return {label:bundle for model_type,label in catalog.items()
            if (bundle:=approved_bundle(model_type)) is not None}


def comparison_status():
    protocol=read_json(suite_root()/'protocol.json')
    if protocol.get('version')==2:return full_comparison_status(protocol)
    reference=ROOT/'models/context-htr-epoch58'
    result=read_json(reference/'result.json')
    provenance=read_json(reference/'provenance.json')
    rows=[{'key':'HTR cải tiến','model_type':'context_htr_v1','status':'completed','ready':True,
           'parameters':provenance.get('parameters'),'validation':result.get('best_single_validation'),
           'test':result.get('official_test_metrics'),'selected_epoch':result.get('selected_epoch'),
           'word_epochs':result.get('word_epochs_completed'),'line_epochs':result.get('line_epochs_completed')}]
    root=suite_root()
    supervisor=read_json(root/'suite_status.json')
    for model_type,label in CATALOG.items():
        run=root/model_type
        state=read_json(run/'status.json')
        result=read_json(run/'result.json')
        provenance=read_json(run/'provenance.json')
        ready=approved_bundle(model_type) is not None
        status='completed' if ready else state.get('status','queued')
        if not ready and status=='completed':
            status='evaluating'
        if supervisor.get('status') in ('failed','interrupted') and supervisor.get('model_type')==model_type:
            status=supervisor['status']
        rows.append({'key':label,'model_type':model_type,'status':status,'ready':ready,
            'stage':state.get('stage'),'epoch':state.get('epoch'),'step':state.get('step'),'steps':state.get('steps'),
            'parameters':provenance.get('parameters'),
            'validation':result.get('best_single_validation') if ready else None,
            'test':result.get('official_test_metrics') if ready else None,
            'selected_epoch':result.get('selected_epoch') if ready else None,
            'word_epochs':result.get('word_epochs_completed') if ready else None,
            'line_epochs':result.get('line_epochs_completed') if ready else None})
    return {'models':rows,'decoder':'greedy CTC','llm':False,'language_model':False,
            'test_note':'Tập test lịch sử 201 dòng, không phải tập độc lập mới.',
            'suite_status':supervisor.get('status','not_started')}


def full_comparison_status(protocol):
    root=suite_root();supervisor=read_json(root/'suite_status.json');rows=[]
    for model_type,label in FULL_CATALOG.items():
        run=root/model_type;state=read_json(run/'status.json');result=read_json(run/'result.json')
        provenance=read_json(run/'provenance.json');ready=approved_bundle(model_type) is not None
        status='completed' if ready else state.get('status','queued')
        if status=='completed' and not ready:status='evaluating'
        if not ready and supervisor.get('status') in ('failed','interrupted') and supervisor.get('model_type')==model_type:
            status=supervisor['status']
        rows.append({'key':label,'model_type':model_type,'status':status,'ready':ready,'stage':state.get('stage'),
            'epoch':state.get('epoch'),'step':state.get('step'),'steps':state.get('steps'),
            'parameters':provenance.get('parameters'),'validation':result.get('validation_by_kind',{}).get('line') if ready else None,
            'test':result.get('test_by_kind',{}).get('line') if ready else None,
            'validation_by_kind':result.get('validation_by_kind') if ready else None,
            'test_by_kind':result.get('test_by_kind') if ready else None,
            'test_macro_cer':result.get('test_macro_cer') if ready else None,
            'validation_macro_cer':result.get('validation_macro_cer') if ready else None,
            'selected_epoch':result.get('selected_epoch') if ready else None,
            'word_epochs':result.get('word_epochs_completed') if ready else None,
            'joint_epochs':result.get('joint_epochs_completed') if ready else None,
            'supports_llm':ready and model_type=='crnn_lstm_v1',
            'llm_context_distillation':bool(result.get('llm_context_distillation'))})
    return {'models':rows,'decoder':'greedy CTC','llm':False,'language_model':False,'full_corpus':True,
            'dataset_counts':protocol.get('dataset_summary',{}).get('split_counts'),
            'suite_status':supervisor.get('status','not_started'),
            'default_model':FULL_CATALOG['crnn_lstm_v1'],
            'test_note':'Tách nhóm nguồn chung cho word, line và paragraph; không trộn test vào train.'}
