# PowerShell script to set up Cognito User Pool
# Adapted from setup_cognito.sh for Windows

if (-not $env:AWS_REGION) {
    $env:AWS_REGION = "us-west-2"
}
Write-Host "Using region $env:AWS_REGION"

# Create User Pool and capture Pool ID
$userPoolResult = aws cognito-idp create-user-pool --pool-name "MyUserPool" --policies '{\"PasswordPolicy\":{\"MinimumLength\":8}}' --region $env:AWS_REGION | ConvertFrom-Json
$POOL_ID = $userPoolResult.UserPool.Id
Write-Host "Pool id: $POOL_ID"

# Create App Client and capture Client ID
$clientResult = aws cognito-idp create-user-pool-client --user-pool-id $POOL_ID --client-name "MyClient" --no-generate-secret --explicit-auth-flows "ALLOW_USER_PASSWORD_AUTH" "ALLOW_REFRESH_TOKEN_AUTH" --region $env:AWS_REGION | ConvertFrom-Json
$CLIENT_ID = $clientResult.UserPoolClient.ClientId
Write-Host "Client ID: $CLIENT_ID"

# Create User
aws cognito-idp admin-create-user --user-pool-id $POOL_ID --username "testuser" --temporary-password "Ganesh@123" --region $env:AWS_REGION --message-action SUPPRESS | Out-Null
Write-Host "Cognito user created"

# Set Permanent Password
aws cognito-idp admin-set-user-password --user-pool-id $POOL_ID --username "testuser" --password "Bharat@123" --region $env:AWS_REGION --permanent | Out-Null
Write-Host "Cognito user password set"

# Save the variables in .env file
$envContent = @"
POOL_ID=$POOL_ID
DISCOVERY_URL=https://cognito-idp.$env:AWS_REGION.amazonaws.com/$POOL_ID/.well-known/openid-configuration
CLIENT_ID=$CLIENT_ID
"@

$envContent | Out-File -FilePath ".env" -Encoding UTF8
Write-Host "----- Environment variables saved in .env -----"
Get-Content ".env"