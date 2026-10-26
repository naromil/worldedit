plugins { application }
repositories { maven { url = uri("https://maven.enginehub.org/repo/") }; mavenCentral() }
dependencies { implementation("com.sk89q.worldedit:worldedit-cli:7.2.15") }
application { mainClass = "com.sk89q.worldedit.cli.CLIWorldEdit" }
