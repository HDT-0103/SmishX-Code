"""Process measurements; Ollama server resource use is separate and not inferred."""
import os
import time


def process_resources():
    result={'client_cpu_seconds':round(time.process_time(),3),'pid':os.getpid(),
            'server_cpu_or_energy':'NOT_MEASURED'}
    try:
        if os.name=='nt':
            import ctypes
            from ctypes import wintypes
            class Memory(ctypes.Structure):
                _fields_=[('cb',wintypes.DWORD),('faults',wintypes.DWORD)]+[(k,ctypes.c_size_t) for k in (
                    'peak','working','paged_peak','paged','nonpaged_peak','nonpaged','pagefile','pagefile_peak')]
            m=Memory();m.cb=ctypes.sizeof(m)
            handle=ctypes.windll.kernel32.GetCurrentProcess
            handle.restype=ctypes.c_void_p
            if ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(handle()),ctypes.byref(m),m.cb):
                result['client_peak_working_set_bytes']=m.peak
        else:
            import resource,sys
            rss=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            result['client_peak_rss_bytes']=rss if sys.platform=='darwin' else rss*1024
    except (ImportError,AttributeError,OSError):
        result['client_memory']='NOT_MEASURED'
    return result
