from argparse import ArgumentParser
from pathlib import Path

from .server import StationServer


def main():
    parser = ArgumentParser(description='启动色栅台或复核内置校样流程')
    sub = parser.add_subparsers(dest='command', required=True)
    serve = sub.add_parser('serve')
    serve.add_argument('--port', type=int, default=8754)
    serve.add_argument('--data', type=Path, default=Path('.chromarail-data'))
    review = sub.add_parser('walkthrough')
    review.add_argument('workflow')
    args = parser.parse_args()
    if args.command == 'serve':
        with StationServer(args.port, args.data) as server:
            print(f'色栅台 http://127.0.0.1:{server.server_port}', flush=True)
            try:
                server.serve_forever()
            except KeyboardInterrupt:
                pass
    else:
        from .walkthrough import run
        run(args.workflow)


if __name__ == '__main__':
    main()
