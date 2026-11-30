def _session_from_config(config):
    import requests
    from api.cipher import AESCipher
    from api.config import GlobalConst as gc

    common = config["common"]
    session = requests.Session()
    session.headers.update(gc.HEADERS)
    custom_ua = common.get("user_agent", "").strip()
    if custom_ua:
        session.headers["User-Agent"] = custom_ua
    cookies = common.get("cookies", "").strip()
    if cookies:
        for item in cookies.split(";"):
            item = item.strip()
            if "=" in item:
                key, value = item.split("=", 1)
                session.cookies.set(key.strip(), value.strip())
        return session

    username = common.get("username", "").strip()
    password = common.get("password", "")
    if not username or not password:
        raise ValueError("请先填写超星手机号和密码，或启用 Cookie 登录")

    cipher = AESCipher()
    response = session.post(
        "https://passport2.chaoxing.com/fanyalogin",
        data={
            "fid": "-1",
            "uname": cipher.encrypt(username),
            "password": cipher.encrypt(password),
            "refer": "https%3A%2F%2Fi.chaoxing.com",
            "t": True,
            "forbidotherlogin": 0,
            "validate": "",
            "doubleFactorLogin": 0,
            "independentId": 0,
        },
        timeout=15,
    )
    try:
        result = response.json()
    except ValueError as exc:
        raise RuntimeError("登录接口返回了非 JSON 响应，可能触发了验证码或网络拦截") from exc
    if response.status_code != 200 or not result.get("status"):
        message = result.get("msg2") or result.get("msg") or "账号登录失败"
        raise RuntimeError(str(message))
    return session


def fetch_courses(config):
    session = _session_from_config(config)
    probe = session.post(
        "https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata",
        headers={"Referer": "https://mooc2-ans.chaoxing.com/mooc-ans/visit/interaction"},
        data={"courseType": 1, "courseFolderId": 0, "query": "", "superstarClass": 0},
        timeout=15,
    )
    if probe.status_code != 200 or "登录" in probe.text[:1000]:
        raise RuntimeError("课程接口访问失败，账号登录状态可能已失效")

    from api.decode import decode_course_list, decode_course_folder

    courses = decode_course_list(probe.text)
    interaction = session.get(
        "https://mooc2-ans.chaoxing.com/mooc2-ans/visit/interaction",
        timeout=15,
    )
    for folder in decode_course_folder(interaction.text):
        response = session.post(
            "https://mooc2-ans.chaoxing.com/mooc2-ans/visit/courselistdata",
            data={"courseType": 1, "courseFolderId": folder["id"], "query": "", "superstarClass": 0},
            timeout=15,
        )
        if response.status_code == 200:
            courses.extend(decode_course_list(response.text))

    unique = {}
    for course in courses:
        key = (str(course.get("courseId", "")), str(course.get("clazzId", "")))
        if key[0] and key not in unique:
            unique[key] = {
                "course_id": key[0],
                "clazz_id": key[1],
                "cpi": str(course.get("cpi", "")),
                "title": course.get("title", "未命名课程"),
                "teacher": course.get("teacher", ""),
                "desc": course.get("desc", ""),
            }
    return list(unique.values())
