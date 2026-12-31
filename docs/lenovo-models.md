# Lenovo models

These laptops have their own speaker settings in Nahimic's official Lenovo package. The app picks them by the exact audio codec and subsystem ID, using the mapping in Nahimic's Windows driver file (`AVoluteNH3Ext.inf`, version 1.3.40.0).

To find your IDs:

```sh
grep -hE '^(Codec|Subsystem Id)' /proc/asound/card*/codec*
```

An ID such as `0x17aa3bf2` is listed below as `17AA3BF2`. The codec must match too.

**Most of these have not been tried on real hardware.** Confirmed by owners: `17AA38D4`, `17AA3CB2` and `17AA3DCB`. Start at a low volume. Laptops whose speaker amplifier does not work properly in Linux need that fixed first; Nahimic cannot do it.

## Realtek ALC257 (56)

`17AA38D2` `17AA38D3` `17AA38D4` `17AA3961` `17AA3962` `17AA3987` `17AA39D5` `17AA39E4` `17AA39E5`
`17AA39E6` `17AA39E8` `17AA39E9` `17AA3BF2` `17AA3BF3` `17AA3BF4` `17AA3BF5` `17AA3BFA` `17AA3BFB`
`17AA3C05` `17AA3C22` `17AA3CB2` `17AA3CB3` `17AA3CB4` `17AA3CB5` `17AA3CB8` `17AA3CBC` `17AA3CBD`
`17AA3CBE` `17AA3CBF` `17AA3D9C` `17AA3D9D` `17AA3DBC` `17AA3DCB` `17AA3DCC` `17AA3DDD` `17AA3DFA`
`17AA3E04` `17AA3E05` `17AA3E16` `17AA3E1C` `17AA3E1D` `17AA3F14` `17AA3F17` `17AA8033` `17AA803A`
`17AA8098` `17AA809C` `17AA80A1` `17AA80B9` `17AA80BC` `17AA80C5` `17AA80FB` `17AA8109` `17AA8111`
`17AA8130` `17AA8135`

## Realtek ALC287 (58)

`17AA3841` `17AA3845` `17AA3846` `17AA3847` `17AA3850` `17AA3851` `17AA3854` `17AA3855` `17AA3859`
`17AA386E` `17AA386F` `17AA3874` `17AA3877` `17AA3878` `17AA3883` `17AA3884` `17AA3886` `17AA38A5`
`17AA38A7` `17AA38A8` `17AA38B4` `17AA38B5` `17AA38B6` `17AA38B7` `17AA38C3` `17AA38CB` `17AA38CD`
`17AA38DF` `17AA38E0` `17AA3906` `17AA3907` `17AA3908` `17AA3926` `17AA3927` `17AA3928` `17AA392C`
`17AA392D` `17AA392E` `17AA3932` `17AA3933` `17AA3934` `17AA3935` `17AA3936` `17AA3937` `17AA3938`
`17AA3939` `17AA3953` `17AA3956` `17AA395A` `17AA395B` `17AA395D` `17AA395E` `17AA3963` `17AA3964`
`17AA3965` `17AA3966` `17AA3968` `17AA3969`

Lenovo desktops in the same driver file are not included: they have no settings for built-in speakers.
