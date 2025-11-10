import redis
import docker

client = docker.from_env()

# Redis 상태 저장소에 연결
r = redis.Redis(host="redis_state", port=6379, decode_responses=True)
POOL_KEY = "container_pool"

def get_available_container():
    return r.lpop(POOL_KEY)

def release_container(container_id):
    try:
        container = client.containers.get(container_id)
        container.stop()
        container.remove()
        print(f"[+] 컨테이너 종료 및 삭제: {container_id}")
    except Exception as e:
        print(f"[!] 컨테이너 삭제 실패: {container_id}, 이유: {e}")


def init_pool(container_ids: list):
    r.delete(POOL_KEY)
    for cid in container_ids:
        r.rpush(POOL_KEY, cid)
