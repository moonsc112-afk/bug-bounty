# Fluid constants and evidence (verified 28 Nov 2026)

## Core

- Liquidity proxy: `0x52Aa899454998Be5b000Ad077a46Bbe360F4e497`
- Liquidity admin: `0x2386dc45added673317ef068992f19421b481f4c`
- Active UserModule: `0x4bDC8816F2f56914B66EbF3786D78872D3a73Ab7`
- Active AdminModule: `0xea78faBC13D603895FE9efe8BB4A4F2c56e5698E`
- LendingFactory: `0x54B91A0D94cb471F37f949c60F7Fa7935b551D03`
- VaultFactory: `0x324c5Dc1fC42c7a4D43d92df1eBA58a54d13Bf2d`
- LiquidityResolver: `0xca13A15de31235A37134B4717021C35A3CF25C60`
- VaultResolver: `0x6943Ed9E53e3713Bf24a92016984254311772F1A`

## Selectors

- `operate(address,int256,int256,address,address,bytes)` = `0xad967e15`
- `operateOnBehalfOf(address,address,int256,int256,address,address,bytes)` = `0xbe73d343`
- `getSigsImplementation(bytes4)` = `0xa5fcc8bc`
- `getUserSupply(address,address)` = `0xee9e836d`
- `pauseUser(address,address[],address[])` = `0xdd4cbf6b` (live mainnet old ABI)
- `pauseUserSupply(address,address[],address[])` = `0xfb161750` (HEAD; live on Arbitrum, Base, Polygon, Plasma)
- `pauseUserBorrow(address,address[],address[])` = `0x84badf18` (HEAD)
- `pauseTokens(address[],bool,bool,bool,bool)` = `0x15a354e2` (HEAD)

## HEAD live on L2 (verified 29 Nov 2026)

- UserModule HEAD `0x6C0C0D0f5F4a9308a49fFC2deC7552c398EFBc8B` on Arbitrum, Base, Polygon, Plasma.
- AdminModule HEAD: Arbitrum/Base `0x4aec739C8f2C27527cA4268D3046518019Ca12DF`, Polygon `0x1df6ffC3D298d0901b8d38e8fD84131B1eA9C1d0`, Plasma `0xC5E4F1f605C1FDb2148fc62b82f46645caC9Fb5B`.
- Mainnet still uses old UserModule `0x4bDC...` and old AdminModule `0xea78...`.
- L2 HEAD pause selectors are registered; mainnet old ABI has no `pauseUserSupply`.
- L2 state: no interest-free supply, no active pause mode, so the precision branch remains unreachable.

## T4

- Mainnet T4 wstETH-ETH vault: `0x528CF7DBBff878e02e48E83De5097F8071af768D`
- Operate implementation: `0x344A067ee9E37d8F93cF35DdAc847217718Ff389`
- Admin: `0x644E0b92Ef00847184acB0679D2F116d1fA66659`
- T4 is absent from all seven audit PDFs.

## Public RPCs used

- Mainnet: `https://ethereum-rpc.publicnode.com`
- Arbitrum: `https://arb1.arbitrum.io/rpc`
- Base: `https://base-rpc.publicnode.com`
- Polygon: `https://polygon-bor-rpc.publicnode.com`
- BNB: `https://bsc-rpc.publicnode.com`

## Evidence

- `E:/audit/fluid/P1-MAP.md`
- `E:/audit/fluid/VERDICT-2026-11-28.md`
- `E:/audit/fluid/LIVE-GAP-AUDIT.md`
- `E:/audit/fluid/PRECISION-POC.md`
- `E:/audit/fluid/AUDIT-COVERAGE.md`
- `E:/audit/fluid/T4-RANKING.md`
- `E:/audit/fluid/tracks/liquidity/deployed_src/`
- `E:/audit/fluid/precision-harness/`
