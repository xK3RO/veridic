; The same as work() in the Swift program, in LLVM's own language.
; v is a % 5 at first, and unknown after that. So it has to be unknown at the call.
declare void @checkpoint(i64)

define i64 @work(i64 %a) !dbg !5 {
    #dbg_value(i64 %a, !8, !DIExpression(DW_OP_constu, 5, DW_OP_mod, DW_OP_stack_value), !10)
    #dbg_value(i64 undef, !8, !DIExpression(), !10)
  call void @checkpoint(i64 %a), !dbg !11
  ret i64 0, !dbg !11
}

!llvm.dbg.cu = !{!0}
!llvm.module.flags = !{!2, !3}

!0 = distinct !DICompileUnit(language: DW_LANG_C, file: !1, isOptimized: true, emissionKind: FullDebug)
!1 = !DIFile(filename: "work.c", directory: "/")
!2 = !{i32 2, !"Debug Info Version", i32 3}
!3 = !{i32 7, !"Dwarf Version", i32 5}
!4 = !DIBasicType(name: "long", size: 64, encoding: DW_ATE_signed)
!5 = distinct !DISubprogram(name: "work", file: !1, line: 1, type: !6, unit: !0, spFlags: DISPFlagDefinition | DISPFlagOptimized, retainedNodes: !9)
!6 = !DISubroutineType(types: !7)
!7 = !{!4, !4}
!8 = !DILocalVariable(name: "v", scope: !5, file: !1, line: 2, type: !4)
!9 = !{!8}
!10 = !DILocation(line: 2, scope: !5)
!11 = !DILocation(line: 4, scope: !5)
