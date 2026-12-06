# -*- coding: utf-8 -*-
"""Запуск веб-версии машины Поста без командной строки."""

import uvicorn

from web.app import app


if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000)
