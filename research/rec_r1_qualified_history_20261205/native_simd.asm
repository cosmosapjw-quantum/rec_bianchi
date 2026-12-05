000000000002f2e0 <rec_microphysics::optical_readout::scale_depths>:
   2f2e0:	48 39 ce             	cmp    %rcx,%rsi
   2f2e3:	48 0f 42 ce          	cmovb  %rsi,%rcx
   2f2e7:	48 85 c9             	test   %rcx,%rcx
   2f2ea:	74 77                	je     2f363 <rec_microphysics::optical_readout::scale_depths+0x83>
   2f2ec:	48 83 f9 04          	cmp    $0x4,%rcx
   2f2f0:	73 04                	jae    2f2f6 <rec_microphysics::optical_readout::scale_depths+0x16>
   2f2f2:	31 c0                	xor    %eax,%eax
   2f2f4:	eb 57                	jmp    2f34d <rec_microphysics::optical_readout::scale_depths+0x6d>
   2f2f6:	48 b8 fc ff ff ff ff 	movabs $0xffffffffffffffc,%rax
   2f2fd:	ff ff 0f
   2f300:	48 21 c8             	and    %rcx,%rax
   2f303:	66 0f 28 c8          	movapd %xmm0,%xmm1
   2f307:	66 0f 14 c8          	unpcklpd %xmm0,%xmm1
   2f30b:	48 8d 34 cd 00 00 00 	lea    0x0(,%rcx,8),%rsi
   2f312:	00
   2f313:	48 83 e6 e0          	and    $0xffffffffffffffe0,%rsi
   2f317:	45 31 c0             	xor    %r8d,%r8d
   2f31a:	66 0f 1f 44 00 00    	nopw   0x0(%rax,%rax,1)
   2f320:	66 42 0f 10 14 07    	movupd (%rdi,%r8,1),%xmm2
   2f326:	66 42 0f 10 5c 07 10 	movupd 0x10(%rdi,%r8,1),%xmm3
   2f32d:	66 0f 59 d1          	mulpd  %xmm1,%xmm2
   2f331:	66 0f 59 d9          	mulpd  %xmm1,%xmm3
   2f335:	66 42 0f 11 14 02    	movupd %xmm2,(%rdx,%r8,1)
   2f33b:	66 42 0f 11 5c 02 10 	movupd %xmm3,0x10(%rdx,%r8,1)
   2f342:	49 83 c0 20          	add    $0x20,%r8
   2f346:	4c 39 c6             	cmp    %r8,%rsi
   2f349:	75 d5                	jne    2f320 <rec_microphysics::optical_readout::scale_depths+0x40>
   2f34b:	eb 11                	jmp    2f35e <rec_microphysics::optical_readout::scale_depths+0x7e>
   2f34d:	f2 0f 10 0c c7       	movsd  (%rdi,%rax,8),%xmm1
   2f352:	f2 0f 59 c8          	mulsd  %xmm0,%xmm1
   2f356:	f2 0f 11 0c c2       	movsd  %xmm1,(%rdx,%rax,8)
   2f35b:	48 ff c0             	inc    %rax
   2f35e:	48 39 c1             	cmp    %rax,%rcx
   2f361:	75 ea                	jne    2f34d <rec_microphysics::optical_readout::scale_depths+0x6d>
   2f363:	c3                   	ret
   2f364:	cc                   	int3
   2f365:	cc                   	int3
   2f366:	cc                   	int3
   2f367:	cc                   	int3
   2f368:	cc                   	int3
   2f369:	cc                   	int3
   2f36a:	cc                   	int3
   2f36b:	cc                   	int3
   2f36c:	cc                   	int3
   2f36d:	cc                   	int3
   2f36e:	cc                   	int3
   2f36f:	cc                   	int3
