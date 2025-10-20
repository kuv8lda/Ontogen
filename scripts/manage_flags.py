#!/usr/bin/env python
"""Feature Flags Introspection CLI (T-P1-014)

Usage:
  python scripts/manage_flags.py list [--format json|table]
  python scripts/manage_flags.py get <flag_name>
  python scripts/manage_flags.py snapshot [--output path]

Commands:
  list      - Show all feature flags and their current values
  get       - Get specific flag value
  snapshot  - Save current flags state to JSON file
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

from core import feature_flags

FLAGS_REGISTRY = {
    'metrics_unified_enable': feature_flags.metrics_unified_enable,
    'metrics_unified_csv': feature_flags.metrics_unified_csv,
    'gen_mapping_v2': feature_flags.gen_mapping_v2,
    'surprise_port_enabled': feature_flags.surprise_port_enabled,
    'enable_semantic_emb': feature_flags.enable_semantic_emb,
}

def list_flags(format='table'):
    """List all flags with current values"""
    data = {name: func() for name, func in FLAGS_REGISTRY.items()}
    
    if format == 'json':
        print(json.dumps(data, indent=2))
    else:
        print(f"{'Flag':<30} {'Value':<10} {'Env Variable'}")
        print("-" * 70)
        env_map = {
            'metrics_unified_enable': 'ONT_METRICS_UNIFIED_ENABLE',
            'metrics_unified_csv': 'ONT_METRICS_UNIFIED_CSV',
            'gen_mapping_v2': 'ONT_GEN_MAPPING_V2',
            'surprise_port_enabled': 'ONT_SURPRISE_PORT_ENABLED',
            'enable_semantic_emb': 'ONT_ENABLE_SEMANTIC_EMB',
        }
        for name, value in data.items():
            env_var = env_map.get(name, 'N/A')
            print(f"{name:<30} {str(value):<10} {env_var}")

def get_flag(name):
    """Get specific flag value"""
    if name not in FLAGS_REGISTRY:
        print(f"Error: Unknown flag '{name}'", file=sys.stderr)
        print(f"Available: {', '.join(FLAGS_REGISTRY.keys())}", file=sys.stderr)
        sys.exit(1)
    value = FLAGS_REGISTRY[name]()
    print(json.dumps({name: value}))

def snapshot(output=None):
    """Save current flags state to JSON"""
    data = {
        'flags': {name: func() for name, func in FLAGS_REGISTRY.items()},
        'timestamp': __import__('datetime').datetime.now().isoformat(),
    }
    
    if output:
        with open(output, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)
        print(f"Snapshot saved to {output}")
    else:
        print(json.dumps(data, indent=2))

def main():
    parser = argparse.ArgumentParser(description='Feature Flags Introspection')
    subparsers = parser.add_subparsers(dest='command', help='Command')
    
    # list
    list_parser = subparsers.add_parser('list', help='List all flags')
    list_parser.add_argument('--format', choices=['json','table'], default='table')
    
    # get
    get_parser = subparsers.add_parser('get', help='Get specific flag')
    get_parser.add_argument('flag_name', help='Flag name')
    
    # snapshot
    snap_parser = subparsers.add_parser('snapshot', help='Save snapshot')
    snap_parser.add_argument('--output', help='Output file path')
    
    args = parser.parse_args()
    
    if not args.command:
        parser.print_help()
        sys.exit(1)
    
    if args.command == 'list':
        list_flags(args.format)
    elif args.command == 'get':
        get_flag(args.flag_name)
    elif args.command == 'snapshot':
        snapshot(args.output)

if __name__ == '__main__':
    main()
