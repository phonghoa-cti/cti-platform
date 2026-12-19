from phonghoa_core.extract import count_by_type, extract_iocs
from phonghoa_core.ioc import IocType

REPORT_VI = """
Chiến dịch lừa đảo giả mạo ngân hàng phát tán file Hoa_don_thang10.docx
qua email ketoan[@]hoadon-dientu[.]top. Khi mở, tài liệu tải mã độc từ
hxxps://cdn-update[.]xyz/payload/loader.exe và kết nối máy chủ C2 tại 45.137.21[.]9
(cổng 443). Mã độc ghi file svchost32.dll vào máy. SHA256 của loader:
E3B0C44298FC1C149AFBF4C8996FB92427AE41E4649B934CA495991B7852B855.
Máy nạn nhân có IP nội bộ 192.168.10.25. Tên miền dự phòng: backup-c2.duckdns.org.
"""


def test_extract_from_vietnamese_report():
    iocs = extract_iocs(REPORT_VI)
    values = {ioc.value for ioc in iocs}

    assert "ketoan@hoadon-dientu.top" in values
    assert "https://cdn-update.xyz/payload/loader.exe" in values
    assert "45.137.21.9" in values
    assert "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855" in values
    assert "backup-c2.duckdns.org" in values


def test_extract_skips_filenames_private_ip_and_inner_domains():
    values = {ioc.value for ioc in extract_iocs(REPORT_VI)}

    assert "hoa_don_thang10.docx" not in values  # tên file, không phải tên miền
    assert "svchost32.dll" not in values
    assert "192.168.10.25" not in values  # IP nội bộ
    assert "cdn-update.xyz" not in values  # đã nằm trong URL, không đếm hai lần
    assert "hoadon-dientu.top" not in values  # đã nằm trong email


def test_extract_deduplicates_and_keeps_order():
    iocs = extract_iocs("evil.com rồi EVIL.COM rồi evil[.]com, sau đó 8.8.4.4")
    assert [i.value for i in iocs] == ["8.8.4.4", "evil.com"] or [i.value for i in iocs] == [
        "evil.com",
        "8.8.4.4",
    ]
    assert len(iocs) == 2


def test_count_by_type():
    counts = count_by_type(extract_iocs(REPORT_VI))
    assert counts[IocType.URL] == 1
    assert counts[IocType.EMAIL] == 1


def test_extract_does_not_cut_values_out_of_longer_tokens():
    # Bốn ca thật từ 44 báo cáo (en-02, en-12, en-13): regex cắt một mẩu khỏi chuỗi dài hơn.
    text = (
        "SNMP OID 1.3.6.1.4.1.9.9.95.1.2.4.1.3.69.65.65.65.65 trên router.\n"
        "Dữ liệu ở C:\\Windows\\NTDS\\nt\nds.dit-++-0 và bản sao ntds.dit.\n"
        "Get-EventLog security | Where-Object {$_.message.contains('user')}\n"
        "http[:]//188.34.188[].7/555/NEWOFFICIALPROGRAMCAUSEOFNEWUPDATE.INI\n"
    )
    assert extract_iocs(text) == []


def test_extract_keeps_ip_and_url_edge_cases():
    text = "C2 8.8.4.4. Tải http://x.com/a?b[0]=1 rồi CN=*.c2[.]workers[.]dev"
    values = [i.value for i in extract_iocs(text)]
    assert values == ["http://x.com/a?b[0]=1", "8.8.4.4", "c2.workers.dev"]
