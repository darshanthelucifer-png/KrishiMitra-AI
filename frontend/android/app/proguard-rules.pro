# Add project specific ProGuard rules here.
# Phase C APK Hardening: R8 Minification & Code Shrinking Rules

# Capacitor Core & Plugin Keep Rules
-keep public class * extends com.getcapacitor.Plugin
-keep public class * extends com.getcapacitor.BridgeActivity
-keep class com.getcapacitor.** { *; }
-keepclassmembers class * {
    @android.webkit.JavascriptInterface <methods>;
}

# Preserve Cordova reflection for plugins
-keep class org.apache.cordova.** { *; }
-dontwarn org.apache.cordova.**
-dontwarn com.getcapacitor.**

# Keep annotations and reflection signatures
-keepattributes *Annotation*,Signature,InnerClasses,EnclosingMethod
-keepclassmembers enum * {
    public static **[] values();
    public static ** valueOf(java.lang.String);
}
