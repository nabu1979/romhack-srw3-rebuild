"""Authored semantic contract for resident music; no game bytes.
Music records retain immutable sequence/header/sample source.  Only the bank
header work copy is mutable; all SDK stop/open/upload/start operations remain.
"""
from dataclasses import dataclass

SECTOR = 2048
MAX_SOURCE = 1024 * 1024
SPU_BYTES = 512 * 1024

@dataclass(frozen=True)
class Request:
    archive_index: int
    aligned_offset: int
    leading: int
    length: int  # includes leading bytes, as original 571FC publishes
    media: int = 1

    def validate(self):
        return (0 <= self.archive_index < 256 and self.media == 1
                and self.aligned_offset >= 0 and self.aligned_offset % SECTOR == 0
                and 0 <= self.leading < SECTOR
                and self.leading + 8 <= self.length <= MAX_SOURCE
                and self.aligned_offset + self.length <= 15893336)

    @property
    def span(self):
        return (self.length + SECTOR - 1) & -SECTOR

    @property
    def key(self):
        return (2, self.archive_index, self.aligned_offset + self.leading,
                self.length - self.leading, 1)  # media fixed by this build

@dataclass(frozen=True)
class Layout:
    sequence_end: int
    header_end: int
    record_length: int

    @classmethod
    def parse(cls, body: bytes):
        if len(body) < 8:
            raise ValueError('short record')
        sequence_end = int.from_bytes(body[:4], 'little')
        header_end = int.from_bytes(body[4:8], 'little') + 4
        if not (9 <= sequence_end <= header_end <= len(body)):
            raise ValueError('record extent')
        if header_end - sequence_end < 32:
            raise ValueError('short bank header')
        bank = body[sequence_end:header_end]
        if bank[:4] != b'pBAV' or int.from_bytes(bank[4:8], 'little') < 5:
            raise ValueError('initial exact bank format')
        programs = int.from_bytes(bank[18:20], 'little')
        samples = bank[22]
        # Original FC46C uses128 program slots for pBAV version>=5.
        table = 32 + 128 * 16 + programs * 512
        if programs > 128 or table + 512 > len(bank):
            raise ValueError('bank tables')
        sample_bytes = sum(int.from_bytes(bank[table+i*2:table+i*2+2], 'little') * 8
                           for i in range(samples+1))
        if sample_bytes > SPU_BYTES or sample_bytes > len(body) - header_end:
            raise ValueError('sample extent')
        return cls(sequence_end, header_end, len(body))

    @property
    def mutable_bytes(self):
        return self.header_end - self.sequence_end

    def copy_arguments(self, source_record, original_destination=0x801A0000):
        return (original_destination + self.sequence_end,
                source_record + self.sequence_end, self.mutable_bytes)

    @staticmethod
    def sequence_pointer(source_record):
        return source_record + 8
