import java.io.File
import java.util.Properties
import org.gradle.internal.os.OperatingSystem

plugins {
    id("com.android.application")
    // The Flutter Gradle Plugin must be applied after the Android and Kotlin Gradle plugins.
    id("dev.flutter.flutter-gradle-plugin")
}

// The computation engine (Rust crate uncertainty-ffi), cross-compiled with
// cargo and the NDK's clang for every Android ABI and packaged as jniLibs.
val engineJniLibs: File = layout.buildDirectory.dir("engineJniLibs").get().asFile

// Signing key of the release build. The keystore and its passwords are not in
// the repository: the four values are read from environment variables (the
// Package workflow) or from android/key.properties (a local build), the
// environment first. Without a keystore the release build is signed with the
// debug key of the machine, so that local builds and forks work; such a
// package does not update one signed with another key. See
// docs/android-signing.md.
val keyProperties = Properties().apply {
    val file = rootProject.file("key.properties")
    if (file.isFile) file.inputStream().use { load(it) }
}

fun signingValue(variable: String, property: String): String? =
    System.getenv(variable)?.takeIf { it.isNotBlank() }
        ?: keyProperties.getProperty(property)?.takeIf { it.isNotBlank() }

val releaseStoreFile = signingValue("ANDROID_KEYSTORE_PATH", "storeFile")
val releaseStorePassword = signingValue("ANDROID_KEYSTORE_PASSWORD", "storePassword")
val releaseKeyAlias = signingValue("ANDROID_KEY_ALIAS", "keyAlias")
val releaseKeyPassword = signingValue("ANDROID_KEY_PASSWORD", "keyPassword")

// A keystore without its passwords or alias is an error and not a reason to
// sign with the debug key: a release must not lose its key unnoticed.
if (releaseStoreFile != null) {
    val missing = listOfNotNull(
        "ANDROID_KEYSTORE_PASSWORD (storePassword)".takeIf { releaseStorePassword == null },
        "ANDROID_KEY_ALIAS (keyAlias)".takeIf { releaseKeyAlias == null },
        "ANDROID_KEY_PASSWORD (keyPassword)".takeIf { releaseKeyPassword == null },
    )
    if (missing.isNotEmpty()) {
        throw GradleException(
            "Release signing: a keystore is given, but not ${missing.joinToString(", ")}. " +
                "Set the environment variables or the entries of android/key.properties " +
                "(docs/android-signing.md)."
        )
    }
}

android {
    namespace = "org.tubitak.ume.uncertainty_app"
    compileSdk = flutter.compileSdkVersion
    ndkVersion = flutter.ndkVersion

    compileOptions {
        sourceCompatibility = JavaVersion.VERSION_17
        targetCompatibility = JavaVersion.VERSION_17
    }

    defaultConfig {
        applicationId = "org.tubitak.ume.uncertainty_app"
        minSdk = flutter.minSdkVersion
        targetSdk = flutter.targetSdkVersion
        // Uses the version code from pubspec.yaml. When using split APKs, 1000 * ABI_VERSION
        // is added automatically by Flutter. (https://developer.android.com/studio/build/configure-apk-splits#configure-APK-versions)
        // You can force using the value of versionCode by specifying the `-P force-version-code-ignoring-abi=true`
        // flag during build.
        versionCode = flutter.versionCode
        versionName = flutter.versionName
    }

    sourceSets {
        getByName("main") {
            jniLibs.srcDir(engineJniLibs)
        }
    }

    signingConfigs {
        if (releaseStoreFile != null) {
            create("release") {
                // A relative path in key.properties is relative to android/app.
                storeFile = file(releaseStoreFile)
                storePassword = releaseStorePassword
                keyAlias = releaseKeyAlias
                keyPassword = releaseKeyPassword
            }
        }
    }

    buildTypes {
        release {
            // The release key if one is configured, otherwise the debug key,
            // so that `flutter run --release` works without a keystore.
            signingConfig = signingConfigs.findByName("release") ?: signingConfigs.getByName("debug")
        }
    }
}

kotlin {
    compilerOptions {
        jvmTarget = org.jetbrains.kotlin.gradle.dsl.JvmTarget.JVM_17
    }
}

flutter {
    source = "../.."
}

// ABI to (Rust target, clang target prefix).
val engineAbis = mapOf(
    "arm64-v8a" to Pair("aarch64-linux-android", "aarch64-linux-android"),
    "armeabi-v7a" to Pair("armv7-linux-androideabi", "armv7a-linux-androideabi"),
    "x86_64" to Pair("x86_64-linux-android", "x86_64-linux-android"),
)

val buildEngine by tasks.registering {
    description = "Builds libuncertainty_ffi.so for all Android ABIs with cargo."
    val repo = rootProject.projectDir.resolve("../..").canonicalFile
    val api = flutter.minSdkVersion
    inputs.dir(repo.resolve("core/src"))
    inputs.dir(repo.resolve("project/src"))
    inputs.dir(repo.resolve("ffi/src"))
    inputs.file(repo.resolve("Cargo.lock"))
    outputs.dir(engineJniLibs)
    doLast {
        val host = when {
            OperatingSystem.current().isMacOsX -> "darwin-x86_64"
            OperatingSystem.current().isWindows -> "windows-x86_64"
            else -> "linux-x86_64"
        }
        val clangDir = android.ndkDirectory.resolve("toolchains/llvm/prebuilt/$host/bin")
        val suffix = if (OperatingSystem.current().isWindows) ".cmd" else ""
        val cargo = System.getenv("CARGO") ?: File(System.getProperty("user.home"), ".cargo/bin/cargo")
            .takeIf { it.exists() }?.path ?: "cargo"
        for ((abi, triple) in engineAbis) {
            val (rustTarget, clangTarget) = triple
            val linker = clangDir.resolve("$clangTarget$api-clang$suffix")
            val envName = "CARGO_TARGET_" + rustTarget.uppercase().replace('-', '_') + "_LINKER"
            providers.exec {
                workingDir = repo
                environment(envName, linker.path)
                environment("CC_" + rustTarget.replace('-', '_'), linker.path)
                environment("AR_" + rustTarget.replace('-', '_'), clangDir.resolve("llvm-ar").path)
                commandLine(cargo, "build", "--release", "-p", "uncertainty-ffi", "--target", rustTarget)
            }.result.get().assertNormalExitValue()
            val out = engineJniLibs.resolve(abi)
            out.mkdirs()
            repo.resolve("target/$rustTarget/release/libuncertainty_ffi.so").copyTo(out.resolve("libuncertainty_ffi.so"), overwrite = true)
        }
    }
}

tasks.named("preBuild") { dependsOn(buildEngine) }
