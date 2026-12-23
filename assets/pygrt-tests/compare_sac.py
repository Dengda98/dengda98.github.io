"""比较 SAC 波形，第二组文件为参考解"""

import sys

from obspy import read

from compare_nc import compare_fields


def read_channels(pattern):
    channels = {}
    for trace in read(pattern, format="SAC"):
        name = trace.stats.channel
        if name in channels:
            raise ValueError(f"{pattern} duplicate channel {name!r}")
        channels[name] = trace
    return channels


def waveforms(pattern, ref_pattern):
    actual = read_channels(pattern)
    reference = read_channels(ref_pattern)
    if actual.keys() != reference.keys():
        raise ValueError(f"{pattern} different channels: {actual.keys() ^ reference.keys()}")

    for name, ref in reference.items():
        trace = actual[name]
        for key in ("npts", "delta", "starttime"):
            if trace.stats[key] != ref.stats[key]:
                raise ValueError(f"{pattern} [{name}] different {key}: {trace.stats[key]} vs {ref.stats[key]}")
        yield name, trace.data, ref.data


if __name__ == "__main__":
    pattern, ref_pattern = sys.argv[1:]
    compare_fields(pattern, waveforms(pattern, ref_pattern))
