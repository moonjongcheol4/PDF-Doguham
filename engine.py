"""PDF 도구함 - PDF 처리 엔진

화면(app.py)과 분리된 순수 기능 모음입니다.
사용 라이브러리는 모두 상업·배포 자유로운 라이선스입니다.
  - pypdf      (BSD-3)
  - pikepdf    (MPL-2.0)
  - pypdfium2  (Apache-2.0 / BSD-3, PDFium: BSD-3)
  - Pillow     (MIT-CMU)
"""
from __future__ import annotations

import io
import os
import re
import sys
import zlib
from dataclasses import dataclass
from typing import Callable, Iterable, Optional

import pikepdf
import pypdfium2 as pdfium
from PIL import Image, ImageOps
from pypdf import PdfReader, PdfWriter

Progress = Optional[Callable[[int, int, str], None]]  # (현재, 전체, 메시지)


def _report(cb: Progress, cur: int, total: int, msg: str = "") -> None:
    if cb:
        cb(cur, total, msg)


class PasswordRequired(Exception):
    """암호가 걸린 PDF를 암호 없이(또는 틀린 암호로) 열려고 할 때."""


# ---------------------------------------------------------------- 공통

def open_reader(path: str, password: Optional[str] = None) -> PdfReader:
    reader = PdfReader(path)
    if reader.is_encrypted:
        result = reader.decrypt(password or "")
        if not result:
            raise PasswordRequired(path)
    return reader


def inspect(path: str) -> dict:
    """파일 확인(빠름): 쪽수, 비밀번호 필요 여부, 잠금 여부, 용량.

    pikepdf(C++)로 한 번만 열어서 큰 파일도 금방 끝남.
    """
    info = {"path": path, "size": os.path.getsize(path), "pages": None,
            "needs_password": False, "encrypted": False, "error": None}
    try:
        with pikepdf.open(path) as pdf:
            info["pages"] = len(pdf.pages)
            info["encrypted"] = pdf.is_encrypted
    except pikepdf.PasswordError:
        info["needs_password"] = True
        info["encrypted"] = True
    except Exception as e:  # 손상된 파일 등
        info["error"] = str(e)
    return info


def inspect_many(paths: list[str], progress: Progress = None) -> list[dict]:
    out = []
    for i, p in enumerate(paths, 1):
        _report(progress, i - 1, len(paths), f"파일 확인 중… {os.path.basename(p)}")
        out.append(inspect(p))
    return out


def needs_password(path: str) -> bool:
    try:
        with pikepdf.open(path):
            return False
    except pikepdf.PasswordError:
        return True


def check_password(path: str, password: str) -> bool:
    try:
        with pikepdf.open(path, password=password):
            return True
    except pikepdf.PasswordError:
        return False


def page_count(path: str, password: Optional[str] = None) -> int:
    with pikepdf.open(path, password=password or "") as pdf:
        return len(pdf.pages)


def parse_ranges(text: str, total: int) -> list[list[int]]:
    """'1-3, 5, 7-9' → [[0,1,2],[4],[6,7,8]] (0부터 시작하는 번호).

    '8-' 처럼 끝을 비우면 마지막 쪽까지, '-3' 은 처음부터 3쪽까지.
    """
    groups: list[list[int]] = []
    text = text.replace("~", "-").replace("，", ",")
    for part in re.split(r"[,\s]+", text.strip()):
        if not part:
            continue
        m = re.fullmatch(r"(\d*)-(\d*)", part)
        if m:
            a = int(m.group(1)) if m.group(1) else 1
            b = int(m.group(2)) if m.group(2) else total
        elif part.isdigit():
            a = b = int(part)
        else:
            raise ValueError(f"'{part}' 은(는) 쪽 번호 형식이 아니에요. 예: 1-3, 5, 7-9")
        if a < 1 or b < 1 or a > total or b > total:
            raise ValueError(f"'{part}' : 이 PDF는 1~{total}쪽까지만 있어요.")
        step = 1 if b >= a else -1
        groups.append([i - 1 for i in range(a, b + step, step)])
    if not groups:
        raise ValueError("쪽 번호를 입력해 주세요. 예: 1-3, 5, 7-9")
    return groups


def _writer_save(writer: PdfWriter, out_path: str) -> None:
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    with open(out_path, "wb") as f:
        writer.write(f)


# ---------------------------------------------------------------- 페이지 구성 (합치기·순서·회전·삭제의 공통 바탕)

@dataclass
class PageRef:
    path: str          # 원본 PDF 경로
    index: int         # 원본에서 몇 번째 쪽(0부터)
    rotate: int = 0    # 추가 회전 각도 (90의 배수)


def build_pdf(pages: list[PageRef], out_path: str,
              passwords: Optional[dict[str, str]] = None,
              progress: Progress = None) -> str:
    """PageRef 목록 순서대로 새 PDF를 만듭니다."""
    passwords = passwords or {}
    readers: dict[str, PdfReader] = {}
    writer = PdfWriter()
    total = len(pages)
    for n, ref in enumerate(pages, 1):
        if ref.path not in readers:
            readers[ref.path] = open_reader(ref.path, passwords.get(ref.path))
        page = writer.add_page(readers[ref.path].pages[ref.index])
        if ref.rotate % 360:
            page.rotate(ref.rotate % 360)
        _report(progress, n, total, f"{n}/{total}쪽 정리 중")
    _writer_save(writer, out_path)
    return out_path


def merge(paths: list[str], out_path: str,
          passwords: Optional[dict[str, str]] = None,
          progress: Progress = None) -> str:
    passwords = passwords or {}
    refs: list[PageRef] = []
    for p in paths:
        n = page_count(p, passwords.get(p))
        refs.extend(PageRef(p, i) for i in range(n))
    return build_pdf(refs, out_path, passwords, progress)


# ---------------------------------------------------------------- 분할

def split(path: str, out_dir: str, mode: str, value: str | int = "",
          password: Optional[str] = None, progress: Progress = None) -> list[str]:
    """mode: 'each'(한 쪽씩) / 'every'(N쪽씩) / 'ranges'(범위마다 한 파일)."""
    reader = open_reader(path, password)
    total = len(reader.pages)
    if mode == "each":
        groups = [[i] for i in range(total)]
    elif mode == "every":
        n = max(1, int(value))
        groups = [list(range(i, min(i + n, total))) for i in range(0, total, n)]
    elif mode == "ranges":
        groups = parse_ranges(str(value), total)
    else:
        raise ValueError(mode)

    base = os.path.splitext(os.path.basename(path))[0]
    os.makedirs(out_dir, exist_ok=True)
    outs = []
    for k, g in enumerate(groups, 1):
        writer = PdfWriter()
        for i in g:
            writer.add_page(reader.pages[i])
        if len(g) == 1:
            label = f"{g[0] + 1}쪽"
        else:
            label = f"{g[0] + 1}-{g[-1] + 1}쪽"
        out = _unique(os.path.join(out_dir, f"{base}_{label}.pdf"))
        _writer_save(writer, out)
        outs.append(out)
        _report(progress, k, len(groups), f"{k}/{len(groups)}개 파일 저장")
    return outs


def _unique(path: str) -> str:
    if not os.path.exists(path):
        return path
    stem, ext = os.path.splitext(path)
    k = 2
    while os.path.exists(f"{stem}({k}){ext}"):
        k += 1
    return f"{stem}({k}){ext}"


# ---------------------------------------------------------------- 압축

# 단계별 설정: (사진 최대 해상도 dpi, JPEG 화질)
COMPRESS_LEVELS = {
    "약하게": (220, 85),
    "보통": (150, 72),
    "강하게": (100, 55),
}
# 목표 용량 맞추기에서 차례로 시도하는 단계 (점점 강하게)
_TARGET_STEPS = [(220, 85), (150, 72), (120, 62), (100, 55), (85, 45), (72, 38), (60, 30)]

_PARALLEL_MIN_IMAGES = 6   # 사진이 이보다 적으면 그냥 한 줄로 처리(일꾼 준비 시간이 더 듦)


def _available_memory_mb() -> int:
    """지금 쓸 수 있는 메모리(MB). 알 수 없으면 넉넉하게 4096."""
    try:
        if sys.platform.startswith("win"):
            import ctypes

            class MEMSTAT(ctypes.Structure):
                _fields_ = [("dwLength", ctypes.c_ulong), ("dwMemoryLoad", ctypes.c_ulong),
                            ("ullTotalPhys", ctypes.c_ulonglong), ("ullAvailPhys", ctypes.c_ulonglong),
                            ("ullTotalPageFile", ctypes.c_ulonglong), ("ullAvailPageFile", ctypes.c_ulonglong),
                            ("ullTotalVirtual", ctypes.c_ulonglong), ("ullAvailVirtual", ctypes.c_ulonglong),
                            ("ullAvailExtendedVirtual", ctypes.c_ulonglong)]
            st = MEMSTAT()
            st.dwLength = ctypes.sizeof(MEMSTAT)
            ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st))
            return int(st.ullAvailPhys // (1024 * 1024))
        with open("/proc/meminfo") as f:
            for line in f:
                if line.startswith("MemAvailable"):
                    return int(line.split()[1]) // 1024
    except Exception:
        pass
    return 4096


def worker_count() -> int:
    """동시에 일할 일꾼 수: CPU 코어 수와 남은 메모리를 보고 정함 (최대 8)."""
    cpus = os.cpu_count() or 2
    by_cpu = cpus if cpus <= 4 else cpus - 1  # 코어가 많으면 화면용으로 하나는 남겨 둠
    by_mem = max(1, (_available_memory_mb() - 600) // 450)  # 일꾼 하나당 넉넉히 450MB
    return int(max(1, min(by_cpu, by_mem, 8)))


def _shrink_payload(job: dict) -> Optional[tuple]:
    """(일꾼이 하는 일) 사진 한 장을 줄여 JPEG 바이트로 돌려줌. 줄일 필요 없으면 None.

    pikepdf 객체가 아니라 순수한 바이트만 주고받으므로 다른 프로세스에서 실행 가능.
    """
    try:
        if job["kind"] == "jpeg":
            im = Image.open(io.BytesIO(job["data"]))
            if im.mode not in ("L", "RGB"):
                return None  # CMYK 등은 색이 틀어질 수 있어 건드리지 않음
            w, h = im.size
            max_px = job["max_px"]
            if job["allow_resize"] and max(w, h) > max_px > 0:
                s = max_px / max(w, h)
                tw, th = max(1, int(w * s)), max(1, int(h * s))
                # 처음부터 작게 읽기: 목표 크기 이상인 1/2·1/4·1/8 크기로만 읽으므로 최종 화질 손실 없음
                im.draft(im.mode, (tw, th))
                im = im.resize((tw, th), Image.LANCZOS)
            else:
                im.load()
        else:
            im = Image.frombytes(job["mode"], job["size"], job["data"])
            w, h = im.size
            max_px = job["max_px"]
            if job["allow_resize"] and max(w, h) > max_px > 0:
                s = max_px / max(w, h)
                im = im.resize((max(1, int(w * s)), max(1, int(h * s))), Image.LANCZOS)
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=job["quality"], optimize=True)
        data = buf.getvalue()
        if len(data) >= job["old_len"] * 0.95:
            return None
        return job["key"], data, im.width, im.height, im.mode
    except Exception:
        return None


def _iter_page_images(page: pikepdf.Page) -> Iterable[pikepdf.Object]:
    seen = set()

    def walk(resources, depth=0):
        if resources is None or depth > 5:
            return
        xobjs = resources.get("/XObject")
        if xobjs is None:
            return
        for _, xo in xobjs.items():
            if not isinstance(xo, pikepdf.Stream):
                continue
            if xo.objgen in seen:
                continue
            seen.add(xo.objgen)
            sub = xo.get("/Subtype")
            if sub == "/Image":
                yield xo
            elif sub == "/Form":
                yield from walk(xo.get("/Resources"), depth + 1)

    yield from walk(page.obj.get("/Resources"))


def _collect_images(pdf: pikepdf.Pdf, progress: Progress = None) -> list[tuple]:
    """PDF 속 사진 목록과, 각 사진이 놓인 쪽의 긴 변 길이(인치)를 모읍니다."""
    targets: dict[tuple, list] = {}
    n = len(pdf.pages)
    for i, page in enumerate(pdf.pages):
        if i % 20 == 0:
            _report(progress, 0, 0, f"파일 분석 중… ({i + 1}/{n}쪽)")
        try:
            box = [float(x) for x in page.mediabox]
            long_in = max(abs(box[2] - box[0]), abs(box[3] - box[1])) / 72.0
        except Exception:
            long_in = 11.7
        for img in _iter_page_images(page):
            prev = targets.get(img.objgen)
            if prev is None:
                targets[img.objgen] = [img, long_in]
            elif prev[1] < long_in:
                prev[1] = long_in
    return [(k, v[0], v[1]) for k, v in targets.items()]


def _make_job(xo: pikepdf.Stream, key, long_in: float, max_dpi: int, quality: int) -> Optional[dict]:
    """사진 하나를 일꾼에게 보낼 작업으로 만듦. 건드리면 안 되는 사진은 None."""
    if xo.get("/ImageMask", False):
        return None
    if int(xo.get("/BitsPerComponent", 8)) < 8:
        return None  # 흑백 1비트 스캔 등은 이미 작음
    filt = xo.get("/Filter")
    filters = [str(f) for f in filt] if isinstance(filt, pikepdf.Array) else ([str(filt)] if filt else [])
    if any(f in ("/JBIG2Decode", "/CCITTFaxDecode", "/JPXDecode") for f in filters):
        return None
    w, h = int(xo.Width), int(xo.Height)
    if w * h < 64 * 64:
        return None
    raw = xo.read_raw_bytes()
    allow_resize = not ("/SMask" in xo or "/Mask" in xo)
    job = dict(key=key, max_px=int(long_in * max_dpi), quality=quality,
               allow_resize=allow_resize, old_len=len(raw))
    cs = xo.get("/ColorSpace")
    simple_cs = cs in (pikepdf.Name("/DeviceRGB"), pikepdf.Name("/DeviceGray")) or (
        isinstance(cs, pikepdf.Array) and len(cs) and cs[0] == pikepdf.Name("/ICCBased"))
    if filters == ["/DCTDecode"] and "/Decode" not in xo and simple_cs:
        # 가장 흔한 경우: JPEG 사진 → 압축된 그대로 일꾼에게 (빠름)
        job.update(kind="jpeg", data=bytes(raw))
        return job
    # 그 밖의 형식은 여기서 풀어서 보냄
    pil = pikepdf.PdfImage(xo).as_pil_image()
    if pil.mode == "CMYK" and "/DCTDecode" in filters:
        return None  # Adobe CMYK JPEG는 색 반전 문제가 잦아 건드리지 않음
    if pil.mode not in ("L", "RGB"):
        pil = pil.convert("L" if pil.mode in ("1", "LA", "I", "I;16", "F") else "RGB")
    job.update(kind="raw", data=pil.tobytes(), mode=pil.mode, size=pil.size)
    return job


def _apply_result(xo: pikepdf.Stream, data: bytes, w: int, h: int, mode: str) -> None:
    xo.write(data, filter=pikepdf.Name("/DCTDecode"))
    xo.Width, xo.Height = w, h
    xo.ColorSpace = pikepdf.Name("/DeviceGray" if mode == "L" else "/DeviceRGB")
    xo.BitsPerComponent = 8
    for k in ("/DecodeParms", "/Decode", "/Intent"):
        if k in xo:
            del xo[k]


class _Shrinker:
    """여러 일꾼(프로세스)으로 사진을 동시에 줄이는 도우미. with 문으로 사용."""

    def __init__(self, n_images: int):
        self.pool = None
        self.workers = 1
        if n_images >= _PARALLEL_MIN_IMAGES:
            self.workers = worker_count()
            if self.workers > 1:
                try:
                    import multiprocessing
                    from concurrent.futures import ProcessPoolExecutor
                    # 일꾼 프로세스가 뜰 때 '켜는 중' 화면이 또 나오지 않게
                    os.environ["PYINSTALLER_SUPPRESS_SPLASH_SCREEN"] = "1"
                    # 윈도우와 같은 방식(spawn)으로 일꾼을 띄움 → 어느 컴퓨터에서나 똑같이 동작
                    self.pool = ProcessPoolExecutor(max_workers=self.workers,
                                                    mp_context=multiprocessing.get_context("spawn"))
                except Exception:
                    self.pool, self.workers = None, 1

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        if self.pool:
            self.pool.shutdown(wait=True, cancel_futures=True)

    def run(self, images: list[tuple], max_dpi: int, quality: int,
            progress: Progress = None, label: str = "사진") -> int:
        """images: _collect_images 결과. 바뀐 사진 수를 돌려줌."""
        total = len(images)
        by_key = {k: xo for k, xo, _ in images}
        changed = 0
        done = 0

        def apply(res):
            nonlocal changed
            if res:
                key, data, w, h, mode = res
                _apply_result(by_key[key], data, w, h, mode)
                changed += 1

        if self.pool is None:
            for key, xo, long_in in images:
                try:
                    job = _make_job(xo, key, long_in, max_dpi, quality)
                    apply(_shrink_payload(job) if job else None)
                except Exception:
                    pass
                done += 1
                _report(progress, done, total, f"{label} {done}/{total}개 줄이는 중")
            return changed

        from concurrent.futures import FIRST_COMPLETED, wait
        in_flight: dict = {}          # 맡긴 작업 → 사진 key
        processed: set = set()        # 끝난(또는 건너뛴) 사진 key
        limit = self.workers * 2      # 메모리를 아끼려고 한 번에 맡기는 양을 제한
        it = iter(images)
        exhausted = False
        try:
            while True:
                while not exhausted and len(in_flight) < limit:
                    try:
                        key, xo, long_in = next(it)
                    except StopIteration:
                        exhausted = True
                        break
                    try:
                        job = _make_job(xo, key, long_in, max_dpi, quality)
                    except Exception:
                        job = None
                    if job is None:
                        processed.add(key)
                        done += 1
                        continue
                    in_flight[self.pool.submit(_shrink_payload, job)] = key
                if not in_flight:
                    break
                finished, _ = wait(list(in_flight), return_when=FIRST_COMPLETED)
                for f in finished:
                    key = in_flight.pop(f)
                    apply(f.result())
                    processed.add(key)
                    done += 1
                _report(progress, done, total, f"{label} {done}/{total}개 줄이는 중 (동시에 {self.workers}개씩)")
        except Exception:
            # 일꾼 쪽에 문제가 생기면(메모리 부족 등) 남은 사진은 한 줄로 차근차근 처리
            try:
                self.pool.shutdown(wait=False, cancel_futures=True)
            except Exception:
                pass
            self.pool, self.workers = None, 1
            rest = [t for t in images if t[0] not in processed]
            return changed + self.run(rest, max_dpi, quality, progress, label)
        return changed


def _save_compact(pdf: pikepdf.Pdf, out_path: str, progress: Progress = None) -> None:
    _report(progress, 0, 0, "파일 저장 중… (큰 파일은 조금 걸려요)")
    pdf.remove_unreferenced_resources()
    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    pdf.save(out_path, compress_streams=True,
             object_stream_mode=pikepdf.ObjectStreamMode.generate)


@dataclass
class CompressResult:
    out_path: str
    before: int
    after: int
    level: str
    reached_target: bool = True

    @property
    def percent(self) -> float:
        return 0 if self.before == 0 else (1 - self.after / self.before) * 100


def compress(path: str, out_path: str, level: str = "보통",
             password: Optional[str] = None, progress: Progress = None) -> CompressResult:
    dpi, q = COMPRESS_LEVELS[level]
    before = os.path.getsize(path)
    _report(progress, 0, 0, "파일 여는 중…")
    with pikepdf.open(path, password=password or "") as pdf:
        images = _collect_images(pdf, progress)
        with _Shrinker(len(images)) as sh:
            sh.run(images, dpi, q, progress)
        _save_compact(pdf, out_path, progress)
    after = os.path.getsize(out_path)
    if after >= before:  # 줄지 않았다면 원본을 그대로 복사
        _copy(path, out_path, password)
        after = os.path.getsize(out_path)
    return CompressResult(out_path, before, after, level)


def compress_to_target(path: str, out_path: str, target_bytes: int,
                       password: Optional[str] = None,
                       progress: Progress = None) -> CompressResult:
    """목표 용량 이하가 될 때까지 단계를 점점 강하게 올려 봅니다."""
    before = os.path.getsize(path)
    if before <= target_bytes:
        _copy(path, out_path, password)
        return CompressResult(out_path, before, os.path.getsize(out_path), "원본 유지(이미 목표 이하)")
    tmp = out_path + ".tmp"
    best_size = None
    steps = len(_TARGET_STEPS)
    with pikepdf.open(path, password=password or "") as probe:
        n_images = len(_collect_images(probe, progress))
    with _Shrinker(n_images) as sh:
        for k, (dpi, q) in enumerate(_TARGET_STEPS, 1):
            label = f"[{k}/{steps}단계] 사진"
            with pikepdf.open(path, password=password or "") as pdf:
                images = _collect_images(pdf, None)
                sh.run(images, dpi, q, progress, label)
                _save_compact(pdf, tmp, progress)
            size = os.path.getsize(tmp)
            if best_size is None or size < best_size:
                best_size = size
                os.replace(tmp, out_path)
            if size <= target_bytes:
                return CompressResult(out_path, before, size, f"{k}단계 ({dpi}dpi, 화질 {q})")
    if os.path.exists(tmp):
        os.remove(tmp)
    return CompressResult(out_path, before, os.path.getsize(out_path), "가장 강한 단계", reached_target=False)


def _copy(path: str, out_path: str, password: Optional[str]) -> None:
    with pikepdf.open(path, password=password or "") as pdf:
        pdf.save(out_path)


# ---------------------------------------------------------------- 사진 → PDF

A4_PT = (595.28, 841.89)


def images_to_pdf(image_paths: list[str], out_path: str, page_mode: str = "A4",
                  margin_mm: float = 10, progress: Progress = None) -> str:
    """page_mode: 'A4'(A4에 맞춰 넣기, 가로 사진은 가로 A4) / 'original'(사진 크기 그대로)."""
    pdf = pikepdf.Pdf.new()
    total = len(image_paths)
    for n, ip in enumerate(image_paths, 1):
        _report(progress, n, total, f"사진 {n}/{total}장 넣는 중")
        with Image.open(ip) as im:
            im = ImageOps.exif_transpose(im)  # 폰 사진 회전 정보 반영
            if im.mode in ("RGBA", "LA", "P"):
                im = im.convert("RGBA")
                bg = Image.new("RGB", im.size, "white")
                bg.paste(im, mask=im.split()[-1])
                im = bg
            elif im.mode not in ("RGB", "L"):
                im = im.convert("RGB")
            w, h = im.size
            dpi = im.info.get("dpi", (96, 96))[0] or 96
            ext = os.path.splitext(ip)[1].lower()
            if ext in (".jpg", ".jpeg"):
                buf = io.BytesIO()
                im.save(buf, "JPEG", quality=92)
                stream = pdf.make_stream(buf.getvalue())
                stream.Filter = pikepdf.Name("/DCTDecode")
            else:
                stream = pdf.make_stream(zlib.compress(im.tobytes(), 6))
                stream.Filter = pikepdf.Name("/FlateDecode")
            stream.Type = pikepdf.Name("/XObject")
            stream.Subtype = pikepdf.Name("/Image")
            stream.Width, stream.Height = w, h
            stream.ColorSpace = pikepdf.Name("/DeviceGray" if im.mode == "L" else "/DeviceRGB")
            stream.BitsPerComponent = 8

        if page_mode == "A4":
            pw, ph = A4_PT if h >= w else (A4_PT[1], A4_PT[0])
            m = margin_mm / 25.4 * 72
            avail_w, avail_h = pw - 2 * m, ph - 2 * m
            s = min(avail_w / w, avail_h / h)
            dw, dh = w * s, h * s
            x, y = (pw - dw) / 2, (ph - dh) / 2
        else:
            pw, ph = w * 72 / dpi, h * 72 / dpi
            dw, dh, x, y = pw, ph, 0, 0

        content = f"q {dw:.3f} 0 0 {dh:.3f} {x:.3f} {y:.3f} cm /Im0 Do Q".encode()
        page = pikepdf.Dictionary(
            Type=pikepdf.Name("/Page"),
            MediaBox=[0, 0, pw, ph],
            Resources=pikepdf.Dictionary(XObject=pikepdf.Dictionary(Im0=stream)),
            Contents=pdf.make_stream(content),
        )
        pdf.pages.append(pikepdf.Page(page))
    _save_compact(pdf, out_path)
    return out_path


# ---------------------------------------------------------------- PDF → 사진

def pdf_to_images(path: str, out_dir: str, dpi: int = 150, fmt: str = "PNG",
                  pages: Optional[list[int]] = None, password: Optional[str] = None,
                  progress: Progress = None) -> list[str]:
    doc = pdfium.PdfDocument(path, password=password)
    try:
        total_pages = len(doc)
        idxs = pages if pages is not None else list(range(total_pages))
        base = os.path.splitext(os.path.basename(path))[0]
        os.makedirs(out_dir, exist_ok=True)
        ext = "jpg" if fmt.upper() in ("JPG", "JPEG") else "png"
        width = len(str(total_pages))
        outs = []
        for n, i in enumerate(idxs, 1):
            _report(progress, n, len(idxs), f"{n}/{len(idxs)}쪽 그림으로 저장")
            pil = doc[i].render(scale=dpi / 72).to_pil()
            out = _unique(os.path.join(out_dir, f"{base}_{str(i + 1).zfill(width)}쪽.{ext}"))
            if ext == "jpg":
                pil.convert("RGB").save(out, "JPEG", quality=92, dpi=(dpi, dpi))
            else:
                pil.save(out, "PNG", dpi=(dpi, dpi))
            outs.append(out)
        return outs
    finally:
        doc.close()


def render_thumbnail(path: str, index: int, max_px: int = 220,
                     password: Optional[str] = None) -> Image.Image:
    doc = pdfium.PdfDocument(path, password=password)
    try:
        page = doc[index]
        w, h = page.get_size()
        scale = max_px / max(w, h)
        return page.render(scale=scale).to_pil()
    finally:
        doc.close()


def render_thumbnails(path: str, max_px: int = 220, password: Optional[str] = None,
                      progress: Progress = None) -> list[Image.Image]:
    doc = pdfium.PdfDocument(path, password=password)
    try:
        out = []
        n = len(doc)
        for i in range(n):
            page = doc[i]
            w, h = page.get_size()
            out.append(page.render(scale=max_px / max(w, h)).to_pil())
            _report(progress, i + 1, n, f"미리보기 {i + 1}/{n}")
        return out
    finally:
        doc.close()


# ---------------------------------------------------------------- 비밀번호

def encrypt(path: str, out_path: str, user_password: str,
            allow_print: bool = True, allow_copy: bool = True,
            password: Optional[str] = None) -> str:
    perms = pikepdf.Permissions(print_lowres=allow_print, print_highres=allow_print,
                                extract=allow_copy, accessibility=True)
    with pikepdf.open(path, password=password or "") as pdf:
        pdf.save(out_path, encryption=pikepdf.Encryption(
            user=user_password, owner=user_password, R=6, allow=perms))
    return out_path


def decrypt(path: str, out_path: str, password: str) -> str:
    try:
        pdf = pikepdf.open(path, password=password)
    except pikepdf.PasswordError:
        raise PasswordRequired(path)
    with pdf:
        pdf.save(out_path)
    return out_path


def is_encrypted(path: str) -> bool:
    try:
        with pikepdf.open(path) as pdf:
            return pdf.is_encrypted
    except pikepdf.PasswordError:
        return True


def human_size(n: int) -> str:
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024
    return f"{n:.1f} GB"
