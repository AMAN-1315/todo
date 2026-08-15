from fastapi import FastAPI
from fastapi import status
from pydantic import BaseModel
from fastapi import status
from fastapi import HTTPException
from fastapi import Response
from typing import Optional
import os
import time

import psycopg2
import psycopg2.extras
from dotenv import load_dotenv

load_dotenv()

DATABASE_URL = os.getenv("DATABASE_URL")

def get_connection():
    conn = psycopg2.connect(DATABASE_URL)
    return conn

def init_DB():
    # postgres container can take a couple seconds to accept connections
    # on a fresh `docker compose up`, so retry instead of crashing right away
    retries = 5
    for attempt in range(retries):
        try:
            conn = get_connection()
            break
        except psycopg2.OperationalError:
            if attempt == retries - 1:
                raise
            time.sleep(2)

    cursor = conn.cursor()

    cursor.execute("""
    CREATE TABLE IF NOT EXISTS tasks(
        id SERIAL PRIMARY KEY,
        title TEXT NOT NULL,
        done BOOLEAN NOT NULL DEFAULT FALSE
    )
    """)

    conn.commit()
    cursor.close()
    conn.close()



app = FastAPI()

init_DB()



class Tasks(BaseModel):
    title: str | None = None
    done : bool=False


# my_tasks = [
#     {"id":1, "title": "Buy rasgulla", "done": False},
#     {"id":2, "title": "Call Srinjoni", "done": False},
#     {"id":3, "title": "build api", "done": False},
# ]
# ^ old in-memory list, not used anymore now that everything goes through postgres



@app.get("/")
async def root():
    return { "name": "Task API", "version": "1.0", "endpoints": ["/tasks"] }

@app.get("/Health")
async def statusof ():
    return {"status":"ok"}

@app.get("/tasks")
async def task():
    conn=get_connection()
    cursor=conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cursor.execute("SELECT * FROM tasks")
    data = cursor.fetchall()
    task_dict = [dict(row) for row in data]
    cursor.close()
    conn.close()

    if task_dict is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"Task not found")


    return {"data":task_dict}

@app.get("/tasks/{id}")
async def gettask(id:int,response:Response):
    conn=get_connection()
    cursor=conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)

    cursor.execute("SELECT * FROM tasks WHERE id = %s", (id,))
    work = cursor.fetchone()
    cursor.close()
    conn.close()

    if work:
        return {"task_details":dict(work)}
    raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"task with id: {id} was not found")

@app.post("/tasks",status_code=status.HTTP_201_CREATED)
async def createtask(task:Tasks):
    task_dict=task.model_dump()
    if (("title" in task_dict and task_dict['title'] is not None) and task_dict["title"] != ""):

        conn = get_connection()
        cursor=conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cursor.execute("INSERT INTO tasks (title, done) VALUES (%s, %s) RETURNING *",
                       (task_dict["title"], task_dict["done"]))
        new_task = cursor.fetchone()

        conn.commit()
        cursor.close()
        conn.close()

        return dict(new_task)
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)

@app.put("/tasks/{id}")
async def updatetask(id:int,task:Tasks):
    task_dict = task.model_dump()
    conn= get_connection()
    cursor=conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    if (("title" in task_dict and task_dict['title'] is not None) and task_dict["title"] != ""):
        cursor.execute("UPDATE tasks SET title = %s, done = %s WHERE id = %s",
            (task_dict["title"], task_dict["done"], id)
        )
        conn.commit()

        if cursor.rowcount == 0:
            cursor.close()
            conn.close()
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

        cursor.execute("SELECT * FROM tasks WHERE id = %s", (id,))
        updated_row = cursor.fetchone()
        cursor.close()
        conn.close()

        return dict(updated_row)
    else:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST)

@app.delete("/tasks/{id}",status_code=status.HTTP_204_NO_CONTENT)
async def deletetask(id:int):
    conn=get_connection()
    cursor=conn.cursor()
    cursor.execute("DELETE FROM tasks WHERE id = %s", (id,))
    conn.commit()

    deleted_count = cursor.rowcount
    cursor.close()
    conn.close()

    if deleted_count == 0:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND)

    return

#checked with SWAGGER UI AND POSTMAN API

#switched from sqlite to postgres for W3 - moved db logic to use DATABASE_URL from .env
