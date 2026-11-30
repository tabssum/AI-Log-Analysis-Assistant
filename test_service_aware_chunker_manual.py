from log_parser import parse_log_lines
from chunker import create_event_chunks


sample_logs = """
2026-11-30T10:00:00 INFO payment-service Gateway connection established
2026-11-30T10:01:00 INFO payment-service Processing payment
2026-11-30T10:02:00 ERROR payment-service Connection timed out
2026-11-30T10:03:00 CRITICAL payment-service Out of memory
2026-11-30T10:04:00 INFO payment-service Restarting service
2026-11-30T10:05:00 INFO auth-service User login successful
2026-11-30T10:06:00 ERROR auth-service Failed password authentication
2026-11-30T10:07:00 INFO auth-service Login retry
"""


entries = parse_log_lines(sample_logs)

chunks = create_event_chunks(
    entries,
    context_entries=2,
)

assert len(chunks) == 2

payment_chunk = next(
    chunk
    for chunk in chunks
    if "payment-service" in chunk.text
)

auth_chunk = next(
    chunk
    for chunk in chunks
    if "auth-service" in chunk.text
)

assert "auth-service" not in payment_chunk.text
assert "payment-service" not in auth_chunk.text

assert 4 in payment_chunk.error_line_numbers
assert 5 in payment_chunk.error_line_numbers

assert 8 in auth_chunk.error_line_numbers

print("Service-aware chunking test passed.")
print("Chunks created:", len(chunks))

for chunk in chunks:

    print("\n--- Chunk", chunk.chunk_index, "---")
    print("Start line:", chunk.start_line_number)
    print("End line:", chunk.end_line_number)
    print("Error lines:", chunk.error_line_numbers)
    print(chunk.text)

print("\nAll assertions passed.")