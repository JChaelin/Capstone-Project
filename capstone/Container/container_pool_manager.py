import docker
import time
import uuid  # UUID 모듈 추가 임포트
from WorkServer.redis_container_pool import init_pool

MAX_CONTAINERS = 6
CHECK_INTERVAL = 5
IMAGE_NAME = "capstone-playwright-worker"

client = docker.from_env()

def get_current_containers():
    return client.containers.list(filters={"label": "type=playwright"})

def create_new_container():
    for attempt in range(5):
        try:
            # UUID 기반 이름 생성 (32자리 중 앞 10자리 사용)
            container_name = f"playwright_{uuid.uuid4().hex[:10]}"
            
            container = client.containers.run(
                IMAGE_NAME,
                name=container_name,
                labels={"type": "playwright"},
                detach=True,
                auto_remove=False,
                tty=True,
            )
            print(f"[+] 생성됨: {container.name}")
            return container.name
        except docker.errors.APIError as e:
            if e.status_code == 409:
                print(f"[!] 이름 중복: {container_name}, 재시도 중...")
                time.sleep(0.5)
                continue
            else:
                raise
    raise RuntimeError("컨테이너 생성 실패: 이름 중복으로 5회 이상 재시도함")

def maintain_pool():
    while True:
        containers = get_current_containers()
        names = [c.name for c in containers]

        while len(names) < MAX_CONTAINERS:
            try:
                new_name = create_new_container()
                names.append(new_name)
            except RuntimeError as e:
                print(f"[ERROR] {e}")
                break

        init_pool(names)
        print(f"[INFO] 현재 컨테이너 수: {len(names)}")
        time.sleep(CHECK_INTERVAL)

if __name__ == "__main__":
    maintain_pool()


