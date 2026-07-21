import gevent.monkey
gevent.monkey.patch_all()

import os

from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.environ.get('ENV_FILE', '.env.dev'))

from app import create_app  # noqa: E402

app = create_app()

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)
