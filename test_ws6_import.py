import sys
import os
sys.path.append('src/3_feature_enrichment')

try:
    from WS6 import SelectionWorkstream
    print('✅ WS6 import successful')

    # Test WS6 instantiation
    ws6 = SelectionWorkstream()
    print('✅ WS6 instantiation successful')
    print(f'   Name: {ws6.name}')
    print(f'   Config max_features: {ws6.selection_config["max_features"]}')

except Exception as e:
    print(f'❌ WS6 import failed: {e}')
    import traceback
    traceback.print_exc()