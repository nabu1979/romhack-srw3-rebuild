# Current

reduced-v2の起動guardと元entry命令前停止は検証済み。full24／v2 28 model scenarios、v2自作runtime9例がPASS。preimage不一致はaux I/O前とpublication前の両方でdiagnostic stopする。

ただし起動はbaseline 17.190343秒に対してv2 24.163975秒で、6.973632秒悪化する（固定Redux/OpenBIOS guest時間）。whole-body CRC除去でfullより5.269498秒速くなったが、現wrapperは高速起動の製品方式として不採用。core成立を調べるための検証用媒体としてのみ扱う。

今回の成功測定は元entry直前で停止しており、title/map/戦闘、永久RAM ownerの寿命、実機動作は未実証。初回baseline-01はobserver handleのGCで停止を逃し元bootstrapを実行した失敗で、性能集計から除外。global保持・強制GC・実callback対照で修正し、新run baseline-02とreduced-v2-01の両方がPASSした。
