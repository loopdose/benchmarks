"""Reproduce the observed supplier-rule limitation without OCR. No retuning."""
import extract,extract_v2
for name in ['Solmare Lda.', 'Solmare Unipessoal Lda.', 'Solmare S.A.', 'Solmare GmbH']:
    outputs=[p.extract(name).get('supplier') for p in (extract,extract_v2)]
    print(name,outputs)
    assert outputs==([name,name] if name.endswith('GmbH') else [None,None])
