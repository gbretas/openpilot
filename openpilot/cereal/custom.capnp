using Cxx = import "/include/c++.capnp";
$Cxx.namespace("cereal");

@0xb526ba661d550a59;

# custom.capnp: a home for empty structs reserved for custom forks
# These structs are guaranteed to remain reserved and empty in mainline
# cereal, so use these if you want custom events in your fork.

# DO rename the structs
# DON'T change the identifier (e.g. @0x81c2f05a394cf4af)

struct CustomReserved0 @0x81c2f05a394cf4af {
}

# H6 MK4 engagement, from selfdrived
struct MadsState @0xaedffd8f31e7b55d {
  longEnabled @0 :Bool;       # engaged with ACC, not steering only
  mismatch @2 :Bool;          # engaged with no panda allowing controls
  mismatchFrames @3 :UInt16;  # consecutive frames of it

  overrideSourceDEPRECATED @1 :OverrideSourceDEPRECATED;

  enum OverrideSourceDEPRECATED {
    none @0;
    brake @1;
    lateralOnly @2;
  }
}

# H6 MK4: why steering is not applied while engaged, from card
struct GwmLatState @0xf35cc4560bbf6ec2 {
  reason @0 :Reason;
  frames @1 :UInt16;          # consecutive frames of it
  aRx @2 :UInt8;              # EPS A_RX_STEER_REQUESTED, 1 while it obeys
  driverTorque @3 :Float32;
  angleErrorDeg @4 :Float32;  # desired - measured

  enum Reason {
    none @0;            # steering applied, or not engaged
    driverOverride @1;
    epsNotObeying @2;
    standstill @3;      # latActive off at a stop
    inactive @4;        # latActive off for another reason
    wheelReturning @5;  # override over, waiting for the wheel near center
  }
}

struct CustomReserved3 @0xda96579883444c35 {
}

struct CustomReserved4 @0x80ae746ee2596b11 {
}

struct CustomReserved5 @0xa5cd762cd951a455 {
}

struct CustomReserved6 @0xf98d843bfd7004a3 {
}

struct CustomReserved7 @0xb86e6369214c01c8 {
}

struct CustomReserved8 @0xf416ec09499d9d19 {
}

struct CustomReserved9 @0xa1680744031fdb2d {
}

struct CustomReserved10 @0xcb9fd56c7057593a {
}

struct CustomReserved11 @0xc2243c65e0340384 {
}

struct CustomReserved12 @0x9ccdc8676701b412 {
}

struct CustomReserved13 @0xcd96dafb67a082d0 {
}

struct CustomReserved14 @0xb057204d7deadf3f {
}

struct CustomReserved15 @0xbd443b539493bc68 {
}

struct CustomReserved16 @0xfc6241ed8877b611 {
}

struct CustomReserved17 @0xa30662f84033036c {
}

struct CustomReserved18 @0xc86a3d38d13eb3ef {
}

struct CustomReserved19 @0xa4f1eb3323f5f582 {
}
